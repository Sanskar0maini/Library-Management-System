from flask import request,session,url_for,redirect,Flask,render_template,flash,jsonify
from math import ceil
from tables import db,Users,Libraryitems,BorrowedResults,managers,Genre
from werkzeug.security import generate_password_hash, check_password_hash
from forms import LoginForm,AddUsers,EditUsers,AddBooks,AddMagazines,AddNewspapers,Issue,Return,EditNewspapers,EditBooks,EditMagazines
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import and_,or_,func,case,select
from functools import wraps
from flask import get_flashed_messages
from datetime import timedelta,date,datetime
from sqlalchemy.orm import joinedload,aliased
from uuid import uuid4

app=Flask(__name__)
app.secret_key="my-secret-key"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///library.db'
db.init_app(app)

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "role" not in session:
                flash("Please login first.")
                return redirect(url_for("login"))
            elif session["role"] != role and session["role"] != "admin":
                flash("You do not have permission to access this page.","danger")
                return redirect(url_for("home"))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

with app.app_context():
    db.create_all()

    if not managers.query.first():
        admin = managers(name="admin1", password=generate_password_hash("admin123"), role="admin",toshowname="Admin")
        clerk = managers(name="clerk1", password=generate_password_hash("clerk123"), role="add_member",toshowname="Clerk")
        issuer = managers(name="issue1", password=generate_password_hash("issue123"), role="issue",toshowname="Issuer")
        returner = managers(name="return1", password=generate_password_hash("return123"), role="return",toshowname="Returner")
        db.session.add_all([admin, clerk, issuer, returner])
        db.session.commit()

@app.route("/", methods=["POST", "GET"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        name = form.user.data
        password = form.password.data
        user = managers.query.filter_by(name=name).first()
        if user and check_password_hash(user.password, password):
            session['user'] = user.name
            session['toshowname']=user.toshowname
            session['role'] = user.role
            session.pop("fixed_user_id", None)
            session.pop("fixed_user_name", None)
            session.pop("fixed_issue_date", None)
            session.pop("borrow_list", None)
            return redirect(url_for("home"))
        else:
            get_flashed_messages()
            flash("Invalid login credentials","danger")
            return redirect(url_for("login"))
    return render_template("login.html", form=form)

# @app.route("/", methods=["POST", "GET"])
# @role_required("admin")
# def add_manager():
#     form = AddManagerForm()
#     if form.validate_on_submit():
#         name = form.name.data
#         password = form.password.data
#         role = form.role.data

#         existing = managers.query.filter_by(name=name).first()
#         if existing:
#             flash("Manager already exists!")
#             return redirect(url_for("add_manager"))

#         new_manager = managers(
#             name=name,
#             password=generate_password_hash(password),
#             role=role
#         )
#         db.session.add(new_manager)
#         db.session.commit()
#         flash(f"{role.title()} created!")
#         return redirect(url_for("home"))
#     return render_template("add_manager.html", form=form)


@app.route("/home")
def home():
    total_users=Users.query.count()
    total_books=Libraryitems.query.filter_by(category="Book").count()
    total_newspapers=Libraryitems.query.filter_by(category="Newspaper").count()
    total_magazines=Libraryitems.query.filter_by(category="Magazine").count()
    total_issued=BorrowedResults.query.filter(BorrowedResults.group_id.isnot(None)).count()
    total_returned = BorrowedResults.query.filter(
    and_(BorrowedResults.issue_status=="Returned", BorrowedResults.group_id.isnot(None))
    ).count()
    total_not_returned=BorrowedResults.query.filter(BorrowedResults.issue_status != "Returned").count()
    return render_template("home.html",total_users=total_users,total_magazines=total_magazines,total_books=total_books,total_newspapers=total_newspapers,
                           total_issued=total_issued,total_returned=total_returned,total_not_returned=total_not_returned)

@app.route("/Member")
def member_home():
    page=request.args.get('page',1,type=int)
    query=request.args.get("query"," ").strip()
    members_query=Users.query
    if query:
            members_query=members_query.filter(or_(
                (Users.name.ilike(f"%{query}%")),
                (Users.email.ilike(f"%{query}%")),   
                (Users.contact.ilike(f"%{query}%"))
            ))

    members = members_query.all()
    per_page=10
    members=members_query.paginate(page=page,per_page=per_page)
    return render_template("Members/membershome.html",members=members)

@app.route("/Member/Edit/<int:member_id>", methods=["POST", "GET"])
def member_edit(member_id):
    member = Users.query.get_or_404(member_id)
    form = EditUsers(obj=member)

    # Get current page number from query string (default: 1)
    page = request.args.get('page', 1, type=int)

    borrowed_raw_paginated = BorrowedResults.query.filter_by(user_id=member_id) \
        .order_by(BorrowedResults.issue_date.desc()) \
        .paginate(page=page, per_page=5)  # 5 records per page

    borrowed_history = []
    for record in borrowed_raw_paginated.items:
        user = Users.query.get(record.user_id)
        item = Libraryitems.query.get(record.item_id)
        
        borrowed_history.append({
            "id": record.id,
            "user_name": user.name if user else "Unknown",
            "item_type": record.item_type,
            "item_id": record.item_id,
            "item_name": item.name if item else "Unknown",
            "issue_date": record.issue_date,
            "tentative_date": record.tentative_date,
            "return_date": record.return_date,
            "return_status": record.return_status,
            "issue_status": record.issue_status,
        })

    if form.validate_on_submit():
        if form.cancel.data:
            return redirect(url_for("member_home"))
        
        member.name = form.name.data
        member.email = form.email.data
        member.contact = form.contact.data
        db.session.commit()
        flash("User Updated Successfully!", "success")
        return redirect(url_for("member_home"))
    
    return render_template(
        "Members/editmembers.html",
        form=form,
        borrowed_history=borrowed_history,
        pagination=borrowed_raw_paginated,
        member=member
    )



@app.route("/Member/Add",methods=["POST","GET"])
@role_required("add_member")
def member_add():
    form=AddUsers()
    if form.validate_on_submit():
        user=form.user.data
        email=form.email.data
        contact=form.contact.data

        new=Users(name=user,email=email,contact=contact)
        db.session.add(new)
        db.session.commit()
        return redirect(url_for("member_home"))
    return render_template("Members/add_users.html",form=form)

@app.route("/Book")
def book_home():
    page=request.args.get('page',1,type=int)
    query=request.args.get("query","").strip()
    books_query=Libraryitems.query.filter_by(category="Book")
    if query:
            books_query=books_query.filter(or_(
                (Libraryitems.genre.ilike(f"%{query}%")),
                (Libraryitems.name.ilike(f"%{query}%")),   
                (Libraryitems.author.ilike(f"%{query}%"))
            ))
    per_page=10
    books=books_query.paginate(page=page,per_page=per_page)
    return render_template("Books/bookshome.html",books=books)


@app.route("/Item/Add", methods=["POST", "GET"])
def add_item():
    categories = ["Book", "Magazine", "Newspaper"]
    genres = [g.name for g in Genre.query.all() if g.name.lower() != "other"]
    genres.sort()
    genres.append("Other")

    # Pre-selected category from query param (if coming from specific page)
    selected_category = request.args.get("category")

    if request.method == "POST":
        category = request.form.get("category") or selected_category
        name = request.form.get("name", "").strip()
        quantity = int(request.form.get("quantity", 0))

        author = None
        genre_name = None
        edition = None
        pub_date = None

        # Handle category-specific fields
        if category == "Book":
            author = request.form.get("author", "").strip()
            selected_genre = request.form.get("genre")
            custom_genre = request.form.get("custom_genre")

            if selected_genre == "Other" and custom_genre:
                genre_name = custom_genre.strip()
                if genre_name not in genres:
                    new_g = Genre(name=genre_name)
                    db.session.add(new_g)
                    db.session.commit()
            else:
                genre_name = selected_genre

        elif category == "Magazine":
            edition = request.form.get("edition", "").strip()

        elif category == "Newspaper":
            pub_date_str = request.form.get("date")
            pub_date = datetime.strptime(pub_date_str, "%Y-%m-%d").date() if pub_date_str else None

        # Check for duplicate
        query = Libraryitems.query.filter_by(name=name, category=category)
        if category == "Book":
            query = query.filter_by(author=author, genre=genre_name)
        elif category == "Magazine":
            query = query.filter_by(edition=edition)
        elif category == "Newspaper":
            query = query.filter_by(date=pub_date)

        existing_item = query.first()
        if existing_item:
            flash(f"A {category} with the same details already exists.", "warning")
            return redirect(url_for("add_item", category=category))

        # Create new item
        new_item = Libraryitems(
            name=name,
            author=author,
            genre=genre_name,
            edition=edition,
            date=pub_date,
            category=category,
            available=quantity
        )

        db.session.add(new_item)
        db.session.commit()
        flash(f"{category} added successfully!", "success")

        # Redirect to correct home page
        if category == "Book":
            return redirect(url_for("book_home"))
        elif category == "Magazine":
            return redirect(url_for("magazine_home"))
        elif category == "Newspaper":
            return redirect(url_for("newspaper_home"))

    return render_template(
        "Items/additems.html",
        categories=categories,
        genres=genres,
        selected_category=selected_category
    )




@app.route("/Item/Edit/<int:item_id>", methods=["POST", "GET"])
def edit_item(item_id):
    item = Libraryitems.query.get_or_404(item_id)
    
    # Determine the form class based on category
    if item.category == "Book":
        form = EditBooks(obj=item)
    elif item.category == "Magazine":
        form = EditMagazines(obj=item)
    elif item.category == "Newspaper":
        form = EditNewspapers(obj=item)
    else:
        flash("Invalid item category.", "danger")
        return redirect(url_for("home"))
    
    # --- Pagination setup ---
    page = request.args.get("page", 1, type=int)
    per_page = 10  # show 10 records per page

    borrowed_history_paginated = BorrowedResults.query.filter_by(
        item_type=item.category.lower() + "s",
        item_id=item_id
    ).order_by(BorrowedResults.issue_date.desc()) \
     .paginate(page=page, per_page=per_page, error_out=False)

    borrowed_history = []
    for record in borrowed_history_paginated.items:
        user = Users.query.get(record.user_id)
        lib_item = Libraryitems.query.get(record.item_id)
        item_name = lib_item.name if lib_item else "Unknown"
    
        borrowed_history.append({
            "user_name": user.name if user else "Unknown",
            "item_type": record.item_type,
            "item_id": record.item_id,
            "item_name": item_name,
            "issue_date": record.issue_date,
            "tentative_date": record.tentative_date,
            "return_date": record.return_date,
            "return_status": record.return_status,
            "issue_status": record.issue_status,
            "id": record.id
        })

    if form.validate_on_submit():
        if form.cancel.data:
            return redirect(url_for(f"{item.category.lower()}_home"))

        # Common fields
        item.name = form.name.data
        
        # Category-specific fields
        if item.category == "Book":
            item.author = form.author.data
            item.genre = form.genre.data
        elif item.category == "Magazine":
            item.edition = form.edition.data
        elif item.category == "Newspaper":
            item.date = form.date.data

        db.session.commit()
        flash(f"{item.category} Updated Successfully!", "success")
        return redirect(url_for(f"{item.category.lower()}_home"))
    
    genres = [g.name for g in Genre.query.order_by(Genre.name).all()]

    return render_template(
        "Items/edititems.html",
        form=form,
        item=item,
        borrowed_history=borrowed_history,
        pagination=borrowed_history_paginated,  # pass pagination object
        genres=genres
    )


@app.route("/Magazine")
def magazine_home():
    page=request.args.get('page',1,type=int)
    query=request.args.get("query"," ").strip()
    magazines_query=Libraryitems.query.filter_by(category="Magazine")
    if query:
            magazines_query=magazines_query.filter(or_(
                (Libraryitems.name.ilike(f"%{query}%")),
                (Libraryitems.edition.ilike(f"%{query}%")),
            ))

    magazines = magazines_query.all()
    per_page=10
    magazines=magazines_query.paginate(page=page,per_page=per_page)
    return render_template("Magazines/magazineshome.html",magazines=magazines)


@app.route("/Newspaper")
def newspaper_home():
    page=request.args.get('page',1,type=int)
    query=request.args.get("query"," ").strip()
    newspapers_query=Libraryitems.query.filter_by(category="Newspaper")
    if query:
            newspapers_query=newspapers_query.filter(or_(
                (Libraryitems.name.ilike(f"%{query}%")),
                (Libraryitems.date.ilike(f"%{query}%")), 
            ))

    newspapers = newspapers_query.all()
    per_page=10
    newspapers=newspapers_query.paginate(page=page,per_page=per_page)
    return render_template("Newspapers/newspapershome.html",newspapers=newspapers)

@app.route("/get_items/<category>/<int:user_id>", methods=["GET"])
def get_items(category, user_id):
    cat_map = {
        "books": "Book",
        "book": "Book",
        "magazines": "Magazine",
        "magazine": "Magazine",
        "newspapers": "Newspaper",
        "newspaper": "Newspaper",
    }
    normalized = cat_map.get((category or "").strip().lower(), category)

    BR = aliased(BorrowedResults)

    # Get items already in borrow_list for this user & category
    borrow_list = session.get("borrow_list", [])
    borrow_list_ids = [
        b["item_id"] for b in borrow_list
        if b["user_id"] == user_id and b["item_type"] == normalized
    ]

    q = (
        db.session.query(Libraryitems)
        .outerjoin(
            BR,
            and_(
                BR.item_id == Libraryitems.id,
                BR.user_id == user_id,
                BR.return_date.is_(None),
            ),
        )
        .filter(
            Libraryitems.category == normalized,
            BR.id.is_(None),
            Libraryitems.available > 0,
            ~Libraryitems.id.in_(borrow_list_ids),   # 👈 also exclude from session
        )
        .order_by(Libraryitems.name.asc())
    )

    items = q.all()
    payload = {"items": [{"id": i.id, "name": i.name} for i in items]}
    return jsonify(payload)


@app.route("/Issue")
@role_required("issue")
def issued_home():
    page = request.args.get("page", 1, type=int)
    query = request.args.get("query", "").strip()

    base_query = BorrowedResults.query
    if query:
        base_query = base_query.join(Users).filter(
            Users.name.ilike(f"%{query}%")
        )

    UserAlias = aliased(Users)

    grouped_query = (
        base_query
        .join(UserAlias, BorrowedResults.user_id == UserAlias.id)
        .with_entities(
            BorrowedResults.group_id.label("group_id"),
            func.min(BorrowedResults.issue_date).label("issue_date"),
            func.min(BorrowedResults.tentative_date).label("tentative_date"),
            func.count(BorrowedResults.id).label("total_items"),
            func.sum(
                case((BorrowedResults.return_date.isnot(None), 1), else_=0)
            ).label("returned_items"),
            UserAlias.name.label("member"),
        )
        .group_by(BorrowedResults.group_id, UserAlias.name)
        .order_by(func.min(BorrowedResults.issue_date).desc())
    )

    # Convert to subquery so pagination works correctly
    subquery = grouped_query.subquery()
    final_query = db.session.query(subquery)

    paginated_groups = final_query.paginate(page=page, per_page=10)

    return render_template(
        "Issued/issuedhome.html",
        groups=paginated_groups,
        query=query
    )


# @app.route("/Issue/Add", methods=["GET", "POST"])
# @role_required("issue")
# def issue_add():
#     if "borrow_list" not in session:
#         session["borrow_list"] = []

#     form = Issue()

#     # Populate user dropdown
#     form.user_id.choices = [(u.id, u.name) for u in Users.query.all()]

#     # Category map
#     category_map = {
#         "books": "Book",
#         "newspapers": "Newspaper",
#         "magazines": "Magazine"
#     }

#     # Pull from URL first, fallback to first user
#     selected_user = request.args.get("user_id", type=int)
#     if not selected_user and form.user_id.choices:
#         selected_user = form.user_id.choices[0][0]

#     selected_type = form.item_type.data or request.args.get("item_type") or "Books"
#     normalized_type = category_map.get(selected_type, selected_type)

#     print("DEBUG → Selected user:", selected_user)
#     print("DEBUG → Selected type:", selected_type)
#     print("DEBUG → Normalized type:", normalized_type)

#     # Query only items not borrowed by this user
#     issued_subq = db.session.query(BorrowedResults.item_id).filter(
#     BorrowedResults.user_id == selected_user,
#     BorrowedResults.return_date.is_(None),
#     BorrowedResults.item_type == normalized_type
#     ).subquery()

#     available_items = Libraryitems.query.filter(
#     Libraryitems.category == normalized_type,
#     Libraryitems.available > 0,
#     ~Libraryitems.id.in_(issued_subq)
#     ).all()

#     form.item.choices = [(item.id, item.name) for item in available_items]


#     if form.validate_on_submit():
#         borrow_list = session.get("borrow_list", [])
#         user_obj = Users.query.get(form.user_id.data)

#         borrow_list.append({
#             "user_id": form.user_id.data,
#             "user_name": user_obj.name if user_obj else "Unknown",
#             "item_id": form.item.data,
#             "item_name": dict(form.item.choices).get(form.item.data, "Unknown"),
#             "item_type": normalized_type,
#             "issue_date": form.issue_date.data.strftime("%Y-%m-%d"),
#             "tentative_date": (form.issue_date.data + timedelta(days=7)).strftime("%Y-%m-%d")
#         })

#         session["borrow_list"] = borrow_list
#         session.modified = True
#         flash("Item added to borrow list!", "success")
#         return redirect(url_for("issue_add", user_id=form.user_id.data))

#     return render_template("Issued/add_issue.html", form=form)

@app.route("/Issue/Add", methods=["GET", "POST"])
@role_required("issue")
def issue_add():
    if "borrow_list" not in session:
        session["borrow_list"] = []

    form = Issue()
    form.process(request.form)
    # Populate all users
    all_users = [(u.id, u.name) for u in Users.query.all()]
    borrow_list = session.get("borrow_list", [])

    if borrow_list:
    # Only allow the user of the first item
      first_user_id = borrow_list[0]["user_id"]
      form.user_id.choices = [u for u in all_users if u[0] == first_user_id]

    # Convert the saved issue_date from string to date
      first_issue_date = datetime.strptime(borrow_list[0]["issue_date"], "%Y-%m-%d").date()

    # On GET → prefill the form but let user see date as readonly
      if request.method == "GET":
        form.issue_date.data = first_issue_date

    # On POST → force WTForms to use the stored borrow_list date
      if request.method == "POST":
        form.issue_date.data = first_issue_date
    else:
      form.user_id.choices = all_users
    # On the very first add, no borrow_list → user can pick freely


    # Category mapping
    category_map = {"books": "Book", "newspapers": "Newspaper", "magazines": "Magazine"}

    selected_user = request.args.get("user_id", type=int) or (form.user_id.choices[0][0] if form.user_id.choices else None)
    selected_type = form.item_type.data or request.args.get("item_type") or "Books"
    normalized_type = category_map.get(selected_type, selected_type)

    # Query available items for selected user
    issued_subq = db.session.query(BorrowedResults.item_id).filter(
        BorrowedResults.user_id == selected_user,
        BorrowedResults.return_date.is_(None),
        BorrowedResults.item_type == normalized_type
    ).subquery()

    borrow_list_ids = [
    b["item_id"] for b in borrow_list
    if b["user_id"] == selected_user and b["item_type"] == normalized_type
    ]

    available_items = Libraryitems.query.filter(
    Libraryitems.category == normalized_type,
    Libraryitems.available > 0,
    ~Libraryitems.id.in_(issued_subq),
    ~Libraryitems.id.in_(borrow_list_ids)  # exclude already in borrow_list
    ).all()

    form.item.choices = [(item.id, item.name) for item in available_items]
    
    if form.validate_on_submit():
        borrow_list = session.get("borrow_list", [])
        user_obj = Users.query.get(form.user_id.data)

        borrow_list.append({
            "user_id": form.user_id.data,
            "user_name": user_obj.name if user_obj else "Unknown",
            "item_id": form.item.data,
            "item_name": dict(form.item.choices).get(form.item.data, "Unknown"),
            "item_type": normalized_type,
            "issue_date": form.issue_date.data.strftime("%Y-%m-%d"),
            "tentative_date": (form.issue_date.data + timedelta(days=7)).strftime("%Y-%m-%d")
        })

        session["borrow_list"] = borrow_list
        session.modified = True
        flash("Item added to borrow list!", "success")
        return redirect(url_for("issue_add", user_id=form.user_id.data))
    else :
        if request.method == "POST":  # Only show on failure
            print("❌ Validation failed:", form.errors)
    return render_template("Issued/add_issue.html", form=form, borrow_list=borrow_list)
  



@app.route("/debug_categories")
def debug_categories():
    categories = db.session.query(Libraryitems.category).distinct().all()
    return {"categories": [c[0] for c in categories]}
@app.route("/Issue/Remove/<int:index>")
@role_required("issue")
def issue_remove(index):
    borrow_list = session.get("borrow_list", [])
    if 0 <= index < len(borrow_list):
        removed = borrow_list.pop(index)
        session["borrow_list"] = borrow_list
        item_name = removed.get('item_name', 'Unknown Item')  # safer access
        flash(f"Removed request for {item_name}", "warning")
    else:
        flash("Invalid item index.", "danger")
    return redirect(url_for("issue_add"))


@app.route("/Issue/Confirm", methods=["POST", "GET"])
@role_required("issue")
def issue_confirm():
    borrow_list = session.get("borrow_list", [])
    if not borrow_list:
        flash("No items in borrow list to confirm.", "warning")
        return redirect(url_for("issue_add"))

    group_id = f"GRP-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:4]}"

    for item in borrow_list:
        # Check if already issued
        existing = BorrowedResults.query.filter_by(
            user_id=item["user_id"],
            item_type=item["item_type"],
            item_id=item["item_id"],
            return_status="Pending"
        ).first()

        if existing:
            user = Users.query.get(item["user_id"])
            user_name = user.name if user else "Unknown"
            flash(f"{item['item_name']} is already issued to {user_name}. Skipped.", "danger")
            continue

        # Get library item safely
        obj = Libraryitems.query.get(item["item_id"])
        if not obj:
            flash(f"Item '{item['item_name']}' not found in library. Skipped.", "danger")
            continue

        # Ensure category matches
        if obj.category != item["item_type"]:
            flash(f"Item '{item['item_name']}' category mismatch. Skipped.", "danger")
            continue

        if obj.available <= 0:
            flash(f"Item '{item['item_name']}' is not available. Skipped.", "danger")
            continue

        # Create borrow record
        borrowed = BorrowedResults(
            user_id=item["user_id"],
            item_type=item["item_type"],
            item_id=item["item_id"],
            issue_date=datetime.strptime(item["issue_date"], "%Y-%m-%d"),
            tentative_date=datetime.strptime(item["tentative_date"], "%Y-%m-%d"),
            issue_status="Issued",
            return_status="Pending",
            group_id=group_id
        )
        db.session.add(borrowed)

        # Update quantities
        obj.available -= 1
        obj.issued += 1

    db.session.commit()
    session.pop("borrow_list", None)
    flash("All valid borrow requests issued successfully!", "success")
    return redirect(url_for("issued_home"))




@app.route("/Issue/Group/<group_id>")
def group_detail(group_id):
    # Join BorrowedResults with Libraryitems to get item names
    group_items = (
        BorrowedResults.query
        .filter_by(group_id=group_id)
        .join(Libraryitems, BorrowedResults.item_id == Libraryitems.id)
        .add_columns(Libraryitems.name.label("item_name"))
        .all()
    )
    # group_items is now list of tuples: (BorrowedResults, item_name)

    return render_template("Issued/group_detail.html", items=group_items, group_id=group_id)



# @app.route("/Return")
# def returned_home():
#     return render_template("returned/returnedhome.html")

@app.route("/Return/Add/<int:id>", methods=["POST", "GET"])
@role_required("return")
def return_add(id):
    active_borrow = BorrowedResults.query.get_or_404(id)
    form = Return()

    # Set default return date to today if the form is not submitted
    if not form.return_date.data:
        form.return_date.data = date.today()

    # Fetch related user and item names
    user = Users.query.get(active_borrow.user_id)
    item = Libraryitems.query.get(active_borrow.item_id)

    if form.validate_on_submit():
      return_date = form.return_date.data
      active_borrow.return_date = return_date
      active_borrow.issue_status = "Returned"
      active_borrow.return_status = "Cleared"

    # Update stock
      if active_borrow.item_type in ["books", "magazines", "newspapers"]:
          item.available += 1
          item.issued -= 1

      db.session.commit()

    # Redirect to group detail page instead of home
      return redirect(url_for("group_detail", group_id=active_borrow.group_id))


    return render_template(
        "returned/add_return.html",
        form=form,
        active_borrow=active_borrow,
        user_name=user.name if user else "Unknown",
        item_name=item.name if item else "Unknown"
    )


# @app.route("/Return/View")
# def return_view():
#     returned=BorrowedResults.query.all()
#     return render_template("returned/returned.html",returns=returned)

@app.route("/Notreturned")
def notreturned_home():
    page = request.args.get("page", 1, type=int)
    query = request.args.get("query", "").strip()

    base_query = BorrowedResults.query

    if query:
        base_query = base_query.join(Users).filter(or_(
            BorrowedResults.item_type.ilike(f"%{query}%"),
            func.strftime("%Y-%m-%d", BorrowedResults.issue_date).ilike(f"%{query}%"),
            func.strftime("%Y-%m-%d", BorrowedResults.tentative_date).ilike(f"%{query}%"),
            Users.email.ilike(f"%{query}%"),
            Users.contact.ilike(f"%{query}%")
        ))

    UserAlias = aliased(Users)

    grouped_query = (
        base_query
        .join(UserAlias, BorrowedResults.user_id == UserAlias.id)
        .with_entities(
            BorrowedResults.group_id.label("group_id"),
            func.min(BorrowedResults.issue_date).label("issue_date"),
            func.min(BorrowedResults.tentative_date).label("tentative_date"),
            func.count(BorrowedResults.id).label("total_items"),
            func.sum(
                case((BorrowedResults.return_date.is_(None), 1), else_=0)
            ).label("not_returned_qty"),
            func.max(
                case(
                    (BorrowedResults.tentative_date < date.today(), 2),
                    (BorrowedResults.tentative_date >= date.today(), 1)
                )
            ).label("worst_status_value"),
            UserAlias.name.label("user_name"),
            UserAlias.email.label("user_email"),
            UserAlias.contact.label("user_contact"),
        )
        .group_by(BorrowedResults.group_id, UserAlias.name, UserAlias.email, UserAlias.contact)
        .having(func.sum(case((BorrowedResults.return_date.is_(None), 1), else_=0)) > 0)
        .order_by(func.min(BorrowedResults.issue_date).desc())
    )

    paginated_groups = grouped_query.paginate(page=page, per_page=10)

    return render_template("not_returned/not_returnedhome.html", groups=paginated_groups, query=query)


# @app.route("/Notreturned/View")
# def notreturned_view():
#     not_returns=BorrowedResults.query.filter(BorrowedResults.return_date==None).all()
#     return render_template("not_returned/not_returned.html",not_returns=not_returns)

@app.route("/Notreturned/Group/<string:group_id>")
def not_returned_group_detail(group_id):
    items = (
    BorrowedResults.query
    .filter_by(group_id=group_id)
    .join(Libraryitems, BorrowedResults.item_id == Libraryitems.id)
    .add_columns(Libraryitems.name.label("item_name"))
    .all()
)


    if not items:
        flash("All items in this group are returned.")
        return redirect(url_for("notreturned_home"))

    # `items[0]` is a tuple: (BorrowedResults, item_name)
    issuer = items[0][0].user.name
    email = items[0][0].user.email
    contact = items[0][0].user.contact

    return render_template("not_returned/not_returned_group_detail.html",
                           items=items,
                           group_id=group_id,
                           issuer=issuer,
                           email=email,
                           contact=contact,
                           current_date=date.today()
                           )




@app.route("/Logout")
def logout():
    session.clear()
    get_flashed_messages()
    flash("You have been logged out.","success")
    return redirect(url_for("login"))
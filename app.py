from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from test_mysql import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash
from admin import admin_bp
from datetime import datetime, timedelta
from functools import wraps

app = Flask(__name__)
app.secret_key = "my_super_secret_key"
app.register_blueprint(admin_bp)

# ---------------------------
# Home page
# ---------------------------
@app.route('/')
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products LIMIT 4")
    products = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('index.html', products=products)

def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None  # Or redirect to login if needed
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

def get_logged_in_user():
    if "user_id" not in session:
        return None

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM users WHERE user_id = %s",
        (session["user_id"],)
    )
    user = cursor.fetchone()

    cursor.close()
    conn.close()

    return user
# ---------------------------
# Helper: Fetch cart items for a user
# ---------------------------
def get_cart_items(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.product_id, c.quantity, p.product_name, p.price, p.image_path
        FROM cart c
        JOIN products p ON c.product_id = p.product_id
        WHERE c.user_id = %s
    """, (user_id,))
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return items
# ---------------------------
# Helper: Clear cart for a user
# ---------------------------
def clear_cart(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cart WHERE user_id=%s", (user_id,))
    conn.commit()
    cursor.close()
    conn.close()

# ---------------------------
# Watches
# ---------------------------
@app.route('/watches')
def watch():
    return render_template('watch.html')

@app.route('/smartwatches')
def smartwatch():
    return render_template('smartwatch.html')

@app.route('/sale')
def sale():
    return render_template('sale.html')

@app.route('/gifting')
def gift():
    return render_template('gift.html')

@app.route('/accessories')
def accessories():
    return render_template('accessories.html')

@app.route("/men-watch")
def men_watch():
    return render_template("men-watch.html")

@app.route("/women-watch")
def women_watch():
    return render_template("women-watch.html")

@app.route("/kids-watch")
def kids_watch():
    return render_template("kids-watch.html")

@app.route("/smartmen")
def smart_men():
    return render_template("smartmen.html")

@app.route("/smartwomen")
def smart_women():
    return render_template("smartwomen.html")

@app.route("/smartkid")
def smart_kids():
    return render_template("smartkid.html")

# ---------------------------
# Gifts
# ---------------------------
@app.route("/gift-for-her")
def gifts_for_her():
    return render_template("gift-for-her.html")

@app.route("/gift-for-him")
def gifts_for_him():
    return render_template("gift-for-him.html")

@app.route("/gift-for-kids")
def gifts_for_kids():
    return render_template("gift-for-kids.html")

@app.route("/gift/couples")
def couples():
    return render_template("couples.html")

# ---------------------------
# Accessories subcategories
# ---------------------------
@app.route("/accessories/smart-watch")
def smart_watch_accessories():
    return render_template("smart-watch-accessories.html")

@app.route("/accessories/bag")
def bag_accessories():
    return render_template("bag-accessories.html")

@app.route("/accessories/fragrance")
def fragrance_accessories():
    return render_template("fragrance-accessories.html")

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("You must log in first!", "warning")
            return redirect(url_for("login_user", next=request.path))
        return f(*args, **kwargs)
    return decorated_function
# ---------------------------
# Cart routes
# ---------------------------

@app.route('/cart')
@login_required
def view_cart():
    user_id = session['user_id']
    cart_items = get_cart_items(user_id)
    total_amount = sum(item['price'] * item['quantity'] for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total_amount=total_amount)

# ----------------------------
# Update Cart Quantity
# ----------------------------
@app.route('/update_cart_quantity/<int:cart_id>', methods=['POST'])
def update_cart_quantity(cart_id):
    if 'user_id' not in session:
        return jsonify({"status": "error", "message": "Please login first!"})

    data = request.get_json()
    delta = int(data.get('delta', 0))
    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Get current quantity & product
        cursor.execute("SELECT quantity, product_id FROM cart WHERE id=%s AND user_id=%s", (cart_id, user_id))
        cart_item = cursor.fetchone()
        if not cart_item:
            return jsonify({"status": "error", "message": "Cart item not found!"})

        new_quantity = cart_item['quantity'] + delta
        if new_quantity < 1:
            new_quantity = 1  # Minimum quantity = 1

        # Update quantity in DB
        cursor.execute("UPDATE cart SET quantity=%s WHERE id=%s AND user_id=%s", (new_quantity, cart_id, user_id))

        # Get product price
        cursor.execute("SELECT price FROM products WHERE product_id=%s", (cart_item['product_id'],))
        product = cursor.fetchone()
        price = product['price'] if product else 0

        conn.commit()
        return jsonify({"status": "success", "new_quantity": new_quantity, "price": price})

    except Exception as e:
        conn.rollback()
        return jsonify({"status": "error", "message": str(e)})

    finally:
        cursor.close()
        conn.close()


# ----------------------------
# Remove Item from Cart
# ----------------------------
@app.route('/remove_from_cart/<int:cart_id>', methods=['POST'])
def remove_from_cart(cart_id):
    if 'user_id' not in session:
        return jsonify({"status": "error", "message": "Please login first!"})

    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM cart WHERE id=%s AND user_id=%s", (cart_id, user_id))
        conn.commit()
        return jsonify({"status": "success"})

    except Exception as e:
        conn.rollback()
        return jsonify({"status": "error", "message": str(e)})

    finally:
        cursor.close()
        conn.close()


@app.route('/payment_cart', methods=['POST', 'GET'])
@login_required
def payment_cart():
    user_id = session['user_id']
    cart_items = get_cart_items(user_id)
    
    if not cart_items:
        flash("Your cart is empty!", "warning")
        return redirect(url_for('view_cart'))

    # Fetch user details
    user = get_logged_in_user()

    # Calculate total
    total_amount = sum(item['price'] * item['quantity'] for item in cart_items)

    # 1️⃣ Create order in DB first
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch latest user address
    cursor.execute("""
        SELECT address_line, city, state, zip_code, country
        FROM user_addresses
        WHERE user_id=%s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))
    address = cursor.fetchone()
    full_address = ""
    if address:
        full_address = f"{address['address_line']}, {address['city']}, {address['state']}, {address['zip_code']}, {address['country']}"

    total_amount = sum(item['price']*item['quantity'] for item in cart_items)

    # Insert order
    cursor.execute("""
        INSERT INTO orders (user_id, total_amount, status, address, created_at)
        VALUES (%s, %s, 'pending', %s, NOW())
    """, (user_id, total_amount, full_address))
    order_id = cursor.lastrowid

    # Insert order items
    for item in cart_items:
        cursor.execute("""
            INSERT INTO order_items (user_id, order_id, product_id, quantity, price)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, order_id, item['product_id'], item['quantity'], item['price']))

    # Clear cart
    cursor.execute("DELETE FROM cart WHERE user_id=%s", (user_id,))
    conn.commit()
    cursor.close()
    conn.close()

    # Redirect to your existing payment.html page
    return redirect(url_for('payment', order_id=order_id))


@app.route('/checkout_cart_payment', methods=['POST'])
@login_required
def checkout_cart_payment():
    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # 1️⃣ Fetch cart items
    cursor.execute("""
        SELECT c.product_id, c.quantity, p.price
        FROM cart c
        JOIN products p ON c.product_id = p.product_id
        WHERE c.user_id=%s
    """, (user_id,))
    cart_items = cursor.fetchall()

    if not cart_items:
        flash("Your cart is empty!", "warning")
        return redirect(url_for('view_cart'))

    # 2️⃣ Calculate total
    total_amount = sum(item['price'] * item['quantity'] for item in cart_items)

    # 3️⃣ Fetch latest user address
    cursor.execute("""
        SELECT address_line, city, state, zip_code, country
        FROM user_addresses
        WHERE user_id=%s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))
    address = cursor.fetchone()
    full_address = ""
    if address:
        full_address = f"{address['address_line']}, {address['city']}, {address['state']}, {address['zip_code']}, {address['country']}"

    # 4️⃣ Create order
    cursor.execute("""
        INSERT INTO orders (user_id, total_amount, status, address, created_at)
        VALUES (%s, %s, 'pending', %s, NOW())
    """, (user_id, total_amount, full_address))
    order_id = cursor.lastrowid

    # 5️⃣ Insert order items
    for item in cart_items:
        cursor.execute("""
            INSERT INTO order_items (user_id, order_id, product_id, quantity, price)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, order_id, item['product_id'], item['quantity'], item['price']))

    # ✅ 6️⃣ Clear cart AFTER order items inserted
    cursor.execute("DELETE FROM cart WHERE user_id=%s", (user_id,))

    conn.commit()
    cursor.close()
    conn.close()

    # 7️⃣ Redirect to payment page
    session['order_id'] = order_id
    return redirect(url_for('payment_page', order_id=order_id))


@app.route('/create_cart_order', methods=['POST'])
@login_required
def create_cart_order():
    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch cart items
    cursor.execute("""
        SELECT c.product_id, c.quantity, p.price
        FROM cart c
        JOIN products p ON c.product_id = p.product_id
        WHERE c.user_id=%s
    """, (user_id,))
    items = cursor.fetchall()

    if not items:
        flash("Cart is empty", "danger")
        return redirect(url_for("view_cart"))

    total_amount = sum(i["price"] * i["quantity"] for i in items)

    # Address
    cursor.execute("""
        SELECT address_line, city, state, zip_code, country
        FROM user_addresses
        WHERE user_id=%s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))
    addr = cursor.fetchone()

    full_address = ""
    if addr:
        full_address = f"{addr['address_line']}, {addr['city']}, {addr['state']}, {addr['zip_code']}, {addr['country']}"

    # Create order
    cursor.execute("""
        INSERT INTO orders (user_id, total_amount, status, address, created_at)
        VALUES (%s,%s,'pending',%s,NOW())
    """, (user_id, total_amount, full_address))
    order_id = cursor.lastrowid

    # Order items
    for i in items:
        cursor.execute("""
            INSERT INTO order_items (user_id, order_id, product_id, quantity, price)
            VALUES (%s,%s,%s,%s,%s)
        """, (user_id, order_id, i["product_id"], i["quantity"], i["price"]))

    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for("payment", order_id=order_id))






# ---------------------------
# Checkout cart: create order
# ---------------------------
# Step 1: Checkout page (summary)

def get_cart_items(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT c.id AS cart_id, c.product_id, c.quantity, 
               p.product_name, p.price, p.image_path
        FROM cart c
        JOIN products p ON c.product_id = p.product_id
        WHERE c.user_id=%s
    """, (user_id,))
    items = cursor.fetchall()
    cursor.close()
    conn.close()
    return items


@app.route("/add_to_cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    if "user_id" not in session:
        return jsonify({"status": "redirect", "url": url_for("login_user")})

    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Check if product already in cart
        cursor.execute(
            "SELECT * FROM cart WHERE user_id=%s AND product_id=%s",
            (user_id, product_id)
        )
        exists = cursor.fetchone()
        if exists:
            return jsonify({"status": "exists"})

        # Insert into cart
        cursor.execute(
            "INSERT INTO cart (user_id, product_id, quantity, created_at) VALUES (%s, %s, %s, NOW())",
            (user_id, product_id, 1)
        )
        conn.commit()
        return jsonify({"status": "success"})

    except Exception as e:
        conn.rollback()
        print("Add to Cart Error:", e)
        return jsonify({"status": "error", "message": str(e)})

    finally:
        cursor.close()
        conn.close()



@app.route('/toggle_favorite/<int:product_id>', methods=['POST'])
@login_required
def toggle_favorite(product_id):
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM favorites WHERE user_id=%s AND product_id=%s",
        (user_id, product_id)
    )
    fav = cursor.fetchone()

    if fav:
        cursor.execute(
            "DELETE FROM favorites WHERE user_id=%s AND product_id=%s",
            (user_id, product_id)
        )
        conn.commit()
        conn.close()
        return jsonify({'status': 'removed'})
    else:
        cursor.execute(
            "INSERT INTO favorites (user_id, product_id) VALUES (%s, %s)",
            (user_id, product_id)
        )
        conn.commit()
        conn.close()
        return jsonify({'status': 'added'})

@app.route('/favorites')
@login_required
def favorites():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT 
            p.*,
            CASE 
                WHEN c.product_id IS NOT NULL THEN 1 
                ELSE 0 
            END AS in_cart
        FROM products p
        JOIN favorites f ON p.product_id = f.product_id
        LEFT JOIN cart c 
            ON p.product_id = c.product_id 
            AND c.user_id = %s
        WHERE f.user_id = %s
    """, (user_id, user_id))

    favorites = cursor.fetchall()
    conn.close()

    return render_template('favorite.html', favorites=favorites)



# ---------------------------
# User Orders
# ---------------------------
@app.route("/order_details", methods=["GET", "POST"])
@login_required
def order_details():
    # If Buy Now single product exists
    single_order = session.get("single_order")
    if single_order:
        items = [single_order]  # single product as list
        total_amount = single_order["price"] * single_order["quantity"]
        total_items = single_order["quantity"]
    else:
        # Otherwise use cart items from DB
        user_id = session['user_id']
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT c.product_id, p.product_name, p.price, p.image_path, c.quantity
            FROM cart c
            JOIN products p ON c.product_id = p.product_id
            WHERE c.user_id=%s
        """, (user_id,))
        items = cursor.fetchall()
        total_amount = sum(i["price"] * i["quantity"] for i in items)
        total_items = sum(i["quantity"] for i in items)
        cursor.close()
        conn.close()

    return render_template("order_details.html", cart_items=items, total_amount=total_amount, total_items=total_items)



# -------------------------
# Create Order (Single + Cart)
# -------------------------



@app.route('/order_details_single')
@login_required
def order_details_single():
    single_order = session.get('single_order')
    if not single_order:
        flash("No product selected", "danger")
        return redirect(url_for('index'))

    user = get_logged_in_user()
    return render_template(
        'order_details_single.html',
        item=single_order,
        user=user
    )

@app.route('/confirm_single_order', methods=['POST'])
@login_required
def confirm_single_order():
    single_order = session.get('single_order')
    if not single_order:
        flash("No product selected!", "danger")
        return redirect(url_for('index'))

    total_amount = single_order['price'] * single_order['quantity']

    order_id = create_order_in_db([single_order], total_amount)

    session.pop('single_order', None)
    session['order_id'] = order_id

    return redirect(url_for('payment', order_id=order_id))


@app.route('/order_success')
@login_required
def order_success():
    return render_template('order_success.html')


def create_order_in_db(items, total_amount):
    """
    Create an order (cart or single product) and insert order items.
    Returns order_id.
    """
    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch latest address
    cursor.execute("""
        SELECT address_line, city, state, zip_code, country
        FROM user_addresses
        WHERE user_id=%s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))
    address = cursor.fetchone()
    full_address = ""
    if address:
        full_address = f"{address['address_line']}, {address['city']}, {address['state']}, {address['zip_code']}, {address['country']}"

    # Insert into orders table
    cursor.execute("""
        INSERT INTO orders (user_id, total_amount, status, address, created_at)
        VALUES (%s, %s, 'pending', %s, NOW())
    """, (user_id, total_amount, full_address))
    order_id = cursor.lastrowid

    # Insert order items
    for item in items:
        cursor.execute("""
            INSERT INTO order_items (user_id, order_id, product_id, quantity, price)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, order_id, item['product_id'], item['quantity'], item['price']))

    conn.commit()
    cursor.close()
    conn.close()
    return order_id


@app.route('/orders')
def user_orders():
    if 'user_id' not in session:
        flash("Please login first to view your orders.")
        return redirect(url_for('register_user', next=request.path))
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM orders WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
    orders_data = cursor.fetchall()
    orders = []
    for order in orders_data:
        cursor.execute("""
            SELECT p.product_name, p.image_path, oi.quantity
            FROM order_items oi
            JOIN products p ON oi.product_id = p.product_id
            WHERE oi.order_id = %s
        """, (order['id'],))
        items = cursor.fetchall()
        orders.append({
            'order_id': order['id'],
            'total_amount': order['total_amount'],
            'status': order['status'],
            'address': order.get('address', ''),
            'created_at': order['created_at'],
            'products': items,
            'quantities': [item['quantity'] for item in items]
        })
    cursor.close()
    conn.close()
    return render_template('orders.html', orders=orders)

@app.route("/track_order/<int:order_id>")
@login_required
def track_order(order_id):
    user_id = session['user_id']

    try:
        # Use your existing DB connection method
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # 1️⃣ Fetch the order for this user
        cursor.execute(
            "SELECT * FROM orders WHERE id=%s AND user_id=%s",
            (order_id, user_id)
        )
        order = cursor.fetchone()
        if not order:
            flash("Order not found.", "danger")
            return redirect(url_for("user_orders"))

        # 2️⃣ Fetch all items in this order
        cursor.execute("""
            SELECT oi.quantity, oi.price, p.product_name
            FROM order_items oi
            JOIN products p ON oi.product_id = p.product_id
            WHERE oi.order_id=%s
        """, (order_id,))
        items = cursor.fetchall()

    except Exception as e:
        flash(f"Database error: {e}", "danger")
        return redirect(url_for("user_orders"))

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    # Calculate estimated delivery and days left
    delivery_date = order['created_at'] + timedelta(days=7)
    days_left = max((delivery_date - datetime.now()).days, 0)

    return render_template(
        "track_order.html",
        order=order,
        items=items,
        delivery_date=delivery_date,
        days_left=days_left
    )

# ---------------------------
# Register / Login / Logout
# ---------------------------
# register.html route (login page)
@app.route('/register', methods=['GET', 'POST'])
def register_user():
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')

        # Validate input
        if not name or not email or not password:
            flash("Please fill in all fields!", "warning")
            return redirect(url_for('register_user'))

        # Hash the password
        hashed_password = generate_password_hash(password)

        # Connect to DB
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        try:
            # Check if email already exists
            cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
            existing_user = cursor.fetchone()
            if existing_user:
                flash("Email already registered. Please log in.", "warning")
                return redirect(url_for('login_user'))

            # Insert new user
            cursor.execute(
                "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                (name, email, hashed_password)
            )
            conn.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for('login_user'))

        except IntegrityError:
            # Catch duplicate email error just in case
            flash("Email already exists!", "warning")
            return redirect(url_for('register_user'))

        finally:
            cursor.close()
            conn.close()

    # GET request
    return render_template('register.html')


# signup.html route
@app.route('/login', methods=['GET', 'POST'])
def login_user():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        name = request.form.get('name', '')  # optional

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Check if the user already exists
        cursor.execute("SELECT user_id, password FROM users WHERE email=%s", (email,))
        existing_user = cursor.fetchone()

        if existing_user:
            # User exists → check password
            db_password = existing_user['password']

            # Check hashed or plain text
            if db_password.startswith("pbkdf2:") or db_password.startswith("scrypt:"):
                password_match = check_password_hash(db_password, password)
            else:
                password_match = (db_password == password)

            if password_match:
                session['user_id'] = existing_user['user_id']
                flash("Login successful!", "success")
                conn.close()
                return redirect(url_for('index'))
            else:
                flash("Email already registered but password is incorrect.", "danger")
                conn.close()
                return redirect(url_for('register_user'))

        # User does not exist → create new user
        hashed_password = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (name, email, hashed_password)
        )
        conn.commit()

        # Log in the new user automatically
        cursor.execute("SELECT user_id FROM users WHERE email=%s", (email,))
        new_user = cursor.fetchone()
        session['user_id'] = new_user['user_id']

        flash("Signup successful! You are now logged in.", "success")
        conn.close()
        return redirect(url_for('index'))

    return render_template('signup.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('index'))


# ---------------------------
# Product / Buy Now
# ---------------------------
@app.route('/product/<int:product_id>')
def product_details(product_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # get product
    cursor.execute(
        "SELECT * FROM products WHERE product_id=%s",
        (product_id,)
    )
    product = cursor.fetchone()

    # check cart
    in_cart = False
    if 'user_id' in session:
        cursor.execute(
            "SELECT * FROM cart WHERE user_id=%s AND product_id=%s",
            (session['user_id'], product_id)
        )
        in_cart = cursor.fetchone() is not None

    # ⭐ check favorite
    is_favorite = False
    if 'user_id' in session:
        cursor.execute(
            "SELECT * FROM favorites WHERE user_id=%s AND product_id=%s",
            (session['user_id'], product_id)
        )
        is_favorite = cursor.fetchone() is not None

    conn.close()

    return render_template(
        'product_details.html',
        product=product,
        in_cart=in_cart,
        is_favorite=is_favorite
    )


@app.route('/products')
def products():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch all products from database
    cursor.execute("SELECT * FROM products")  
    all_products = cursor.fetchall()

    cursor.close()
    conn.close()

    # Render the products.html template and pass all products
    return render_template('products.html', products=all_products)


@app.route('/buy_now/<int:product_id>', methods=['POST'])
@login_required
def buy_now(product_id):
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch product
    cursor.execute("SELECT * FROM products WHERE product_id=%s", (product_id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()

    if not product:
        flash("Product not found!", "danger")
        return redirect(url_for('index'))

    # Save single order in session
    single_order = {
        'product_id': product['product_id'],
        'product_name': product['product_name'],
        'price': product['price'],
        'quantity': 1,
        'image_path': product['image_path']
    }
    session['single_order'] = single_order

    return redirect(url_for('order_details_single'))

@app.route('/checkout_single', methods=['POST'])
@login_required
def checkout_single():
    single_order = session.get('single_order')
    if not single_order:
        flash("No product selected!", "danger")
        return redirect(url_for('index'))

    total_amount = single_order['price'] * single_order['quantity']

    # ✅ Use the renamed helper
    order_id = create_order_in_db([single_order], total_amount)

    session['order_id'] = order_id
    session.pop('single_order')

    return redirect(url_for('payment', order_id=order_id))



# ---------------------------
# Profile
# ---------------------------
# Profile Dashboard
@app.route('/profile')
@login_required
def profile():
    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT name, email, password FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    return render_template("profile.html", user=user)


# Update Profile Page
@app.route('/profile/update', methods=['GET', 'POST'])
@login_required
def update_profile():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT name, email, password FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()

    if request.method == "POST":
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        cursor.execute("""
            UPDATE users
            SET name=%s, email=%s, password=%s
            WHERE user_id=%s
        """, (name, email, password, user_id))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Profile updated successfully!", "success")
        return redirect(url_for('profile'))

    cursor.close()
    conn.close()
    return render_template("update_profile.html", user=user)


# Add Address Page
@app.route('/profile/add_address', methods=['GET', 'POST'])
@login_required
def add_address():
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        address_line = request.form['address_line']
        city = request.form.get('city', '')
        state = request.form.get('state', '')
        zip_code = request.form.get('zip_code', '')
        country = request.form.get('country', 'India')

        cursor.execute("""
            INSERT INTO user_addresses (user_id, address_line, city, state, zip_code, country)
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (user_id, address_line, city, state, zip_code, country))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Address added successfully!", "success")
        return redirect(url_for('profile'))

    cursor.close()
    conn.close()
    return render_template("add_address.html")

@app.route("/profile/orders")
@login_required
def profile_orders():
    user_id = session["user_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM orders
        WHERE user_id=%s
        ORDER BY created_at DESC
    """, (user_id,))

    orders = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("profile_orders.html", orders=orders)

# ---------------------------
# Order Details (Address / Summary)
# ---------------------------
# Payment page (common for both single order and cart order)




@app.route('/payment/single', methods=['POST'])
@login_required
def payment_single():
    product_id = request.form.get("product_id")
    quantity = int(request.form.get("quantity", 1))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT price FROM products WHERE product_id=%s", (product_id,))
    product = cursor.fetchone()

    total_amount = product["price"] * quantity

    # Save order here (orders table)
    cursor.execute("""
        INSERT INTO orders (user_id, total_amount, payment_method)
        VALUES (%s, %s, %s)
    """, (session["user_id"], total_amount, "COD"))

    conn.commit()
    conn.close()

    return redirect(url_for("order_success"))


@app.route("/process-payment-single", methods=["POST"])
@login_required
def process_payment_single():
    order = session.get("single_order")
    if not order:
        return jsonify({"status": "failed"})

    # Optionally save order to DB here if needed
    session.pop("single_order", None)
    return jsonify({"status": "success"})


@app.route('/process-single-order-payment', methods=['POST'])
@login_required
def process_single_order_payment():
    single_order = session.get('single_order')
    if not single_order:
        flash("No product selected!", "danger")
        return redirect(url_for('products'))

    user_id = session['user_id']
    total_amount = single_order["price"] * single_order["quantity"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # 🔹 Fetch latest user address
    cursor.execute("""
        SELECT address_line, city, state, zip_code, country
        FROM user_addresses
        WHERE user_id=%s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))
    address = cursor.fetchone()
    full_address = ""
    if address:
        full_address = f"{address['address_line']}, {address['city']}, {address['state']}, {address['zip_code']}, {address['country']}"

    # Insert into orders with address
    cursor.execute("""
        INSERT INTO orders (user_id, total_amount, status, address, created_at)
        VALUES (%s, %s, 'pending', %s, NOW())
    """, (user_id, total_amount, full_address))
    order_id = cursor.lastrowid

    # Insert order items
    cursor.execute("""
        INSERT INTO order_items (user_id, order_id, product_id, quantity, price)
        VALUES (%s, %s, %s, %s, %s)
    """, (user_id, order_id, single_order["product_id"], single_order["quantity"], single_order["price"]))

    conn.commit()
    cursor.close()
    conn.close()

    # Remove single_order from session
    session.pop('single_order', None)

    return redirect(url_for('payment', order_id=order_id))
   

@app.route('/checkout/payment/<int:order_id>')
def payment_page(order_id):
    # Example order fetch
    order = {'order_id': order_id, 'product_name': 'Smart Watch', 'quantity': 1, 'price': 2000}
    return render_template('payment.html', order=order, order_id=order_id)

@app.route("/checkout/cod", methods=["GET", "POST"])
def cod_checkout():
    user_id = session.get("user_id")

    if not user_id:
        return redirect("/login")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT name, address
        FROM users
        WHERE id = %s
    """, (user_id,))

    user_info = cursor.fetchone()

    # SAFETY fallback
    if not user_info:
        user_info = {"name": "", "address": ""}

    if request.method == "POST":
        address = request.form.get("address")

        # Save address only if not already saved
        if address and not user_info["address"]:
            cursor.execute("""
                UPDATE users SET address=%s WHERE id=%s
            """, (address, user_id))
            conn.commit()

        return jsonify({"status": "success"})

    return render_template("cod.html", user_info=user_info)


# ---------------------------
# Payment Page (Common)
# ---------------------------
@app.route('/payment/<int:order_id>', methods=['GET', 'POST'])
@login_required
def payment(order_id):
    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM orders WHERE id=%s AND user_id=%s",
        (order_id, user_id)
    )
    order = cursor.fetchone()

    cursor.execute("""
        SELECT oi.quantity, oi.price,
               p.product_name, p.image_path
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        WHERE oi.order_id=%s
    """, (order_id,))
    items = cursor.fetchall()

    if request.method == 'POST':
        # ✅ MARK PAID
        cursor.execute(
            "UPDATE orders SET status='Paid' WHERE id=%s AND user_id=%s",
            (order_id, user_id)
        )

        # ✅ CLEAR CART (ONLY AFTER PAYMENT)
        cursor.execute(
            "DELETE FROM cart WHERE user_id=%s",
            (user_id,)
        )

        conn.commit()
        cursor.close()
        conn.close()

        return redirect(url_for("order_success"))

    cursor.close()
    conn.close()

    return render_template(
        "payment.html",
        order=order,
        items=items,
        order_id=order_id
    )

# ---------------------------
# UPI Payment
# ---------------------------
@app.route('/upi_payment/<int:order_id>', methods=['GET', 'POST'])
@login_required
def upi_payment(order_id):
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        upi_id = request.form['upi_id']

        cursor.execute(
            "UPDATE users SET upi_id=%s WHERE user_id=%s",
            (upi_id, user_id)
        )

        cursor.execute(
            "UPDATE orders SET status=%s WHERE id=%s AND user_id=%s",
            ('Paid', order_id, user_id)
        )

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({"success": True})

    cursor.execute("SELECT upi_id FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    return render_template(
        'upi_payment.html',
        upi_id=user['upi_id'] if user else '',
        order_id=order_id
    )




# ---------------------------
# Card Payment
# ---------------------------
@app.route('/card_payment/<int:order_id>', methods=['GET'])
def card_payment(order_id):
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get user info (for auto-filling card details)
    cursor.execute("SELECT * FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()  # will be None if first time

    # Get order items
    cursor.execute("""
        SELECT oi.quantity, oi.price, p.product_name, p.image_path
        FROM order_items oi
        JOIN products p ON oi.product_id = p.product_id
        WHERE oi.order_id=%s
    """, (order_id,))
    order_items = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('card_payment.html', user=user, order_items=order_items, order_id=order_id)
# ---------------------------
# COD Payment
# ---------------------------
@app.route('/cod_payment/<int:order_id>')
@login_required
def cod_payment(order_id):
    user_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get latest address of user
    cursor.execute("""
        SELECT address_line, city, state, zip_code
        FROM user_addresses
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT 1
    """, (user_id,))
    address = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template(
        'cod_payment.html',
        order_id=order_id,
        address=address
    )

@app.route('/paynow/cod/<int:order_id>', methods=['POST'])
@login_required
def paynow_cod(order_id):
    user_id = session['user_id']
    address = request.json.get('address')

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE orders
        SET status=%s, address=%s
        WHERE id=%s AND user_id=%s
    """, ('Paid', address, order_id, user_id))

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({
        "status": "success",
        "message": "Payment successful"
    })


# ---------------------------
# Pay Now (for all payment methods)

@app.route("/paynow/<method>/<int:order_id>", methods=["POST"])
def paynow(method, order_id):
    if "user_id" not in session:
        return jsonify({"status": "error", "message": "User not logged in!"})

    user_id = session["user_id"]
    data = request.get_json()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # 1️⃣ Save payment info to users table
        if method == "card":
            cursor.execute(
                """
                UPDATE users
                SET card_number=%s, card_expiry=%s, card_cvv=%s
                WHERE user_id=%s
                """,
                (data.get("card_number"), data.get("card_expiry"), data.get("card_cvv"), user_id)
            )
        elif method == "upi":
            cursor.execute(
                "UPDATE users SET upi_id=%s WHERE user_id=%s",
                (data.get("upi_id"), user_id)
            )

        # 2️⃣ Update order status only (cannot use payment_method)
        cursor.execute(
            """
            UPDATE orders
            SET status=%s
            WHERE id=%s AND user_id=%s
            """,
            ("Paid", order_id, user_id)
        )

        # 3️⃣ Clear cart for this user
        cursor.execute(
            "DELETE FROM cart WHERE user_id=%s",
            (user_id,)
        )

        conn.commit()
        return jsonify({"status": "success"})

    except Exception as e:
        conn.rollback()
        print("Payment Error:", e)  # exact error in console
        return jsonify({"status": "error", "message": str(e)})

    finally:
        cursor.close()
        conn.close()


# ---------------------------
# Run App
# ---------------------------
if __name__ == "__main__":
    app.run(debug=True)

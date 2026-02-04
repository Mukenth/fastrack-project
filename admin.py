# admin.py
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from test_mysql import get_db_connection
import os

# ------------------- CREATE BLUEPRINT -------------------
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# ------------------- ADMIN LOGIN REQUIRED DECORATOR -------------------
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            flash("Please login first", "warning")
            return redirect(url_for('admin.admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# ------------------- DASHBOARD -------------------
@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    conn = get_db_connection()
    if not conn:
        flash("Database connection failed", "danger")
        return redirect(url_for('admin.admin_login'))

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("admin_dashboard.html", products=products)

# ------------------- ADD PRODUCT -------------------
@admin_bp.route("/add-product", methods=["GET", "POST"])
@admin_required
def add_product():
    if request.method == "POST":
        product_name = request.form.get("product_name")
        price = request.form.get("price")
        description = request.form.get("description")
        image_file = request.files.get("image")
        image_path = None

        if image_file:
            image_path = image_file.filename
            save_path = os.path.join("static/image", image_path)
            image_file.save(save_path)

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO products (product_name, price, description, image_path)
            VALUES (%s, %s, %s, %s)
        """, (product_name, price, description, image_path))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Product added successfully!", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("admin_add_product.html")

# ------------------- EDIT PRODUCT -------------------
@admin_bp.route("/edit-product/<int:product_id>", methods=["GET", "POST"])
@admin_required
def edit_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        product_name = request.form.get("product_name")
        price = request.form.get("price")
        description = request.form.get("description")
        image_file = request.files.get("image")

        if image_file:
            image_path = image_file.filename
            save_path = os.path.join("static/image", image_path)
            image_file.save(save_path)
            cursor.execute("""
                UPDATE products SET product_name=%s, price=%s, description=%s, image_path=%s
                WHERE product_id=%s
            """, (product_name, price, description, image_path, product_id))
        else:
            cursor.execute("""
                UPDATE products SET product_name=%s, price=%s, description=%s
                WHERE product_id=%s
            """, (product_name, price, description, product_id))

        conn.commit()
        flash("Product updated successfully!", "success")
        cursor.close()
        conn.close()
        return redirect(url_for("admin.dashboard"))

    cursor.execute("SELECT * FROM products WHERE product_id=%s", (product_id,))
    product = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template("admin_edit_product.html", product=product)

# ------------------- DELETE PRODUCT -------------------
@admin_bp.route("/delete-product/<int:product_id>", methods=["POST"])
@admin_required
def delete_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Remove from cart
        cursor.execute("DELETE FROM cart WHERE product_id=%s", (product_id,))
        # Remove from order_items
        cursor.execute("DELETE FROM order_items WHERE product_id=%s", (product_id,))
        # Delete product permanently
        cursor.execute("DELETE FROM products WHERE product_id=%s", (product_id,))
        conn.commit()
        flash("Product deleted permanently", "success")
    except Exception as e:
        conn.rollback()
        flash(str(e), "danger")
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for("admin.dashboard"))

# ------------------- ADMIN LOGIN -------------------
@admin_bp.route('/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == "POST":
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admin WHERE email = %s", (email,))
        admin = cursor.fetchone()
        cursor.close()
        conn.close()

        if admin and admin['password'] == password:
            session['admin_logged_in'] = True
            session['admin_id'] = admin['admin_id']
            flash("Logged in successfully", "success")
            return redirect(url_for('admin.dashboard'))
        else:
            flash("Invalid email or password", "danger")

    return render_template('admin_login.html')

# ------------------- ADMIN LOGOUT -------------------
@admin_bp.route('/logout')
@admin_required
def admin_logout():
    session.clear()
    flash("Logged out successfully", "success")
    return redirect(url_for('admin.admin_login'))

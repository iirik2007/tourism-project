import hashlib
import os
import uuid
import mysql.connector
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Tourist Trips & Groups Management",
    page_icon="✈️",
    layout="wide",
)

st.markdown(
    """
    <style>
        .stApp {
            direction: ltr;
            text-align: left;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "iirik2007")
UPLOAD_DIR = "trip_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_connection():
    cfg = st.secrets["mysql"]
    return mysql.connector.connect(
        host=cfg["host"],
        port=int(cfg["port"]),
        database=cfg["database"],
        user=cfg["user"],
        password=cfg["password"],
        ssl_disabled=False,
    )


def init_database():
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                phone VARCHAR(20) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trips (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(150) NOT NULL,
                destination VARCHAR(150) NOT NULL,
                trip_date DATE NOT NULL,
                price DECIMAL(10, 2) NOT NULL,
                available_seats INT NOT NULL DEFAULT 20,
                image_url TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                trip_id INT NOT NULL,
                seats_booked INT NOT NULL DEFAULT 1,
                total_price DECIMAL(10, 2) NOT NULL,
                status VARCHAR(30) DEFAULT 'Confirmed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (trip_id) REFERENCES trips(id) ON DELETE CASCADE
            );
        """)
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def save_uploaded_image(uploaded_file, fallback_path: str = "") -> str:
    # Uploaded files live on temporary disk and disappear when the app restarts.
    # Prefer pasting permanent image links (one per line).
    if uploaded_file is None:
        return fallback_path
    ext = os.path.splitext(uploaded_file.name)[1].lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        ext = ".jpg"
    filename = f"{uuid.uuid4().hex}{ext}"
    full_path = os.path.join(UPLOAD_DIR, filename)
    with open(full_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return (fallback_path.strip() + "\n" + full_path).strip()


def parse_images(image_field) -> list[str]:
    """image_url can hold several links, one per line (or separated by commas/spaces)."""
    if not image_field or not isinstance(image_field, str):
        return []
    parts = image_field.replace(",", "\n").split()
    result = []
    for p in parts:
        p = p.strip()
        if p.startswith(("http://", "https://")) or os.path.exists(p):
            result.append(p)
    return result


def render_trip_image(image_url: str | None):
    images = parse_images(image_url)
    if not images:
        st.info("No image added for this trip.")
        return
    st.image(images[0], use_container_width=True)
    rest = images[1:]
    if rest:
        cols = st.columns(min(len(rest), 3))
        for i, img in enumerate(rest):
            with cols[i % len(cols)]:
                st.image(img, use_container_width=True)


def register_user(name: str, phone: str, password: str) -> tuple[bool, str]:
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM users WHERE phone = %s", (phone.strip(),))
        if cursor.fetchone():
            return False, "This phone number is already registered."

        hashed = hash_password(password)
        cursor.execute(
            "INSERT INTO users (name, phone, password) VALUES (%s, %s, %s)",
            (name.strip(), phone.strip(), hashed),
        )
        conn.commit()
        user_id = cursor.lastrowid
        return True, (user_id, name.strip(), phone.strip())
    except mysql.connector.Error as err:
        return False, f"Error while creating account: {err}"
    finally:
        cursor.close()
        conn.close()


def login_user(phone: str, password: str):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        hashed = hash_password(password)
        cursor.execute(
            "SELECT id, name, phone FROM users WHERE phone = %s AND password = %s",
            (phone.strip(), hashed),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def get_trips() -> list[dict]:
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM trips ORDER BY trip_date ASC, id DESC")
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def add_trip(title, destination, trip_date, price, available_seats, image_url, description):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO trips (title, destination, trip_date, price, available_seats, image_url, description)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (title, destination, trip_date, price, available_seats, image_url, description),
        )
        conn.commit()
        return True, None
    except mysql.connector.Error as err:
        return False, str(err)
    finally:
        cursor.close()
        conn.close()


def update_trip(trip_id, title, destination, trip_date, price, available_seats, image_url, description):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            UPDATE trips
            SET title = %s, destination = %s, trip_date = %s, price = %s,
                available_seats = %s, image_url = %s, description = %s
            WHERE id = %s
            """,
            (title, destination, trip_date, price, available_seats, image_url, description, trip_id),
        )
        conn.commit()
        return True, None
    except mysql.connector.Error as err:
        return False, str(err)
    finally:
        cursor.close()
        conn.close()


def delete_trip(trip_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM trips WHERE id = %s", (trip_id,))
        conn.commit()
        return True, None
    except mysql.connector.Error as err:
        return False, str(err)
    finally:
        cursor.close()
        conn.close()


def create_booking(user_id: int, trip: dict, seats_booked: int):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT available_seats, price FROM trips WHERE id = %s", (trip["id"],))
        row = cursor.fetchone()
        if not row:
            return False, "Trip not found."
        current_seats, unit_price = int(row[0]), float(row[1])
        if seats_booked > current_seats:
            return False, f"Only {current_seats} seat(s) available."

        total_price = seats_booked * unit_price
        cursor.execute(
            """
            INSERT INTO bookings (user_id, trip_id, seats_booked, total_price, status)
            VALUES (%s, %s, %s, %s, 'Confirmed')
            """,
            (user_id, trip["id"], seats_booked, total_price),
        )
        cursor.execute(
            "UPDATE trips SET available_seats = available_seats - %s WHERE id = %s",
            (seats_booked, trip["id"]),
        )
        conn.commit()
        return True, f"Booking confirmed! Total: ${total_price:.2f}"
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Booking failed: {err}"
    finally:
        cursor.close()
        conn.close()


def get_bookings_df() -> pd.DataFrame:
    conn = get_connection()
    try:
        query = """
            SELECT
                b.id AS booking_id,
                u.name AS traveler_name,
                u.phone AS traveler_phone,
                t.title AS trip_title,
                t.destination,
                b.seats_booked,
                b.total_price,
                b.status,
                b.created_at
            FROM bookings b
            JOIN users u ON b.user_id = u.id
            JOIN trips t ON b.trip_id = t.id
            ORDER BY b.created_at DESC
        """
        return pd.read_sql(query, conn)
    finally:
        conn.close()


# Session state setup
if "user" not in st.session_state:
    st.session_state.user = None
if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

try:
    init_database()
except Exception as e:
    st.error(f"Database connection error: {e}")
    st.stop()

# Sidebar: Account & Navigation
with st.sidebar:
    st.title("✈️ Tourism System")

    if st.session_state.user:
        u = st.session_state.user
        st.success(f"Signed in as: **{u['name']}**")
        st.caption(f"Phone: {u['phone']}")
        if st.button("Sign Out", use_container_width=True):
            st.session_state.user = None
            st.rerun()
    else:
        auth_tab = st.radio("Account", ["Sign In", "Create Account"], horizontal=True)
        if auth_tab == "Sign In":
            with st.form("login_form"):
                login_phone = st.text_input("Phone Number")
                login_pass = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In", use_container_width=True)
                if submitted:
                    if not login_phone or not login_pass:
                        st.warning("Please enter both phone number and password.")
                    else:
                        user_row = login_user(login_phone, login_pass)
                        if user_row:
                            st.session_state.user = user_row
                            st.success("Welcome back!")
                            st.rerun()
                        else:
                            st.error("Invalid phone number or password.")
        else:
            with st.form("register_form"):
                reg_name = st.text_input("Full Name")
                reg_phone = st.text_input("Phone Number")
                reg_pass = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Create Account", use_container_width=True)
                if submitted:
                    if not reg_name or not reg_phone or not reg_pass:
                        st.warning("Please fill in all fields.")
                    else:
                        ok, result = register_user(reg_name, reg_phone, reg_pass)
                        if ok:
                            uid, uname, uphone = result
                            st.session_state.user = {"id": uid, "name": uname, "phone": uphone}
                            st.success("Account created successfully!")
                            st.rerun()
                        else:
                            st.error(result)

    st.divider()
    page = st.radio("Pages", ["Trips & Booking", "Admin Panel"])

# Main Pages
if page == "Trips & Booking":
    st.title("🌍 Available Tourist Trips")
    st.caption("Browse upcoming group trips, view photos, and book your seats.")

    trips = get_trips()
    if not trips:
        st.info("No trips available right now. Add trips from the Admin Panel.")
    else:
        for trip in trips:
            with st.container(border=True):
                col_img, col_info = st.columns([1.2, 2])
                with col_img:
                    render_trip_image(trip.get("image_url"))
                with col_info:
                    st.subheader(trip["title"])
                    st.write(f"**Destination:** {trip['destination']}")
                    st.write(f"**Date:** {trip['trip_date']}  |  **Price:** ${float(trip['price']):.2f} / seat")
                    st.write(f"**Available Seats:** {trip['available_seats']}")
                    if trip.get("description"):
                        st.write(trip["description"])

                    if int(trip["available_seats"]) <= 0:
                        st.warning("Sold out")
                    elif not st.session_state.user:
                        st.info("Please sign in or create an account from the sidebar to book this trip.")
                    else:
                        max_seats = int(trip["available_seats"])
                        seats_to_book = st.number_input(
                            "Seats to book",
                            min_value=1,
                            max_value=max_seats,
                            value=1,
                            step=1,
                            key=f"seats_{trip['id']}",
                        )
                        if st.button("Book Trip", key=f"book_btn_{trip['id']}"):
                            ok, msg = create_booking(st.session_state.user["id"], trip, int(seats_to_book))
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

elif page == "Admin Panel":
    st.title("🛠️ Admin Panel")

    if not st.session_state.admin_authenticated:
        with st.form("admin_login_form"):
            admin_pass_input = st.text_input("Admin Password", type="password")
            if st.form_submit_button("Unlock Admin Panel"):
                if admin_pass_input == ADMIN_PASSWORD:
                    st.session_state.admin_authenticated = True
                    st.rerun()
                else:
                    st.error("Incorrect admin password.")
        st.stop()

    if st.button("Lock Admin Panel"):
        st.session_state.admin_authenticated = False
        st.rerun()

    tab_add, tab_manage, tab_bookings = st.tabs(["Add New Trip", "Manage Trips", "Bookings"])

    with tab_add:
        st.subheader("Add a New Trip")
        with st.form("add_trip_form", clear_on_submit=True):
            title = st.text_input("Trip Title")
            destination = st.text_input("Destination")
            trip_date = st.date_input("Trip Date")
            price = st.number_input("Price per Seat ($)", min_value=0.0, value=100.0, step=10.0)
            available_seats = st.number_input("Available Seats", min_value=1, value=20, step=1)
            uploaded_img = st.file_uploader(
                "Upload Trip Image (from your files)",
                type=["png", "jpg", "jpeg", "webp"],
            )
            image_url_input = st.text_area("Image URLs (optional, one link per line)")
            description = st.text_area("Trip Description")

            submitted = st.form_submit_button("Add Trip", use_container_width=True)
            if submitted:
                if not title or not destination:
                    st.warning("Trip title and destination are required.")
                else:
                    final_image = save_uploaded_image(uploaded_img, image_url_input.strip())
                    ok, err = add_trip(
                        title.strip(),
                        destination.strip(),
                        trip_date,
                        float(price),
                        int(available_seats),
                        final_image,
                        description.strip(),
                    )
                    if ok:
                        st.success("Trip added successfully!")
                        st.rerun()
                    else:
                        st.error(f"Failed to add trip: {err}")

    with tab_manage:
        st.subheader("Edit or Delete Existing Trips")
        trips = get_trips()
        if not trips:
            st.info("No trips found.")
        else:
            trip_options = {f"#{t['id']} — {t['title']} ({t['destination']})": t for t in trips}
            selected_label = st.selectbox("Select a Trip", list(trip_options.keys()))
            selected_trip = trip_options[selected_label]

            render_trip_image(selected_trip.get("image_url"))

            with st.form(f"edit_trip_form_{selected_trip['id']}"):
                e_title = st.text_input("Trip Title", value=selected_trip["title"])
                e_dest = st.text_input("Destination", value=selected_trip["destination"])
                e_date = st.date_input("Trip Date", value=selected_trip["trip_date"])
                e_price = st.number_input(
                    "Price per Seat ($)",
                    min_value=0.0,
                    value=float(selected_trip["price"]),
                    step=10.0,
                )
                e_seats = st.number_input(
                    "Available Seats",
                    min_value=0,
                    value=int(selected_trip["available_seats"]),
                    step=1,
                )
                e_uploaded_img = st.file_uploader(
                    "Replace Image from Files (optional)",
                    type=["png", "jpg", "jpeg", "webp"],
                    key=f"up_edit_{selected_trip['id']}",
                )
                e_img_url = st.text_area(
                    "Image URLs (one link per line)",
                    value=selected_trip.get("image_url") or "",
                )
                e_desc = st.text_area(
                    "Trip Description",
                    value=selected_trip.get("description") or "",
                )

                col_save, col_del = st.columns(2)
                with col_save:
                    save_clicked = st.form_submit_button("Save Changes", use_container_width=True)
                with col_del:
                    delete_clicked = st.form_submit_button("Delete Trip", use_container_width=True)

                if save_clicked:
                    final_img = save_uploaded_image(e_uploaded_img, e_img_url.strip())
                    ok, err = update_trip(
                        selected_trip["id"],
                        e_title.strip(),
                        e_dest.strip(),
                        e_date,
                        float(e_price),
                        int(e_seats),
                        final_img,
                        e_desc.strip(),
                    )
                    if ok:
                        st.success("Trip updated successfully!")
                        st.rerun()
                    else:
                        st.error(f"Update failed: {err}")

                if delete_clicked:
                    ok, err = delete_trip(selected_trip["id"])
                    if ok:
                        st.success("Trip deleted.")
                        st.rerun()
                    else:
                        st.error(f"Delete failed: {err}")

    with tab_bookings:
        st.subheader("All Bookings")
        try:
            df_bookings = get_bookings_df()
            if df_bookings.empty:
                st.info("No bookings yet.")
            else:
                st.dataframe(df_bookings, use_container_width=True)
        except Exception as e:
            st.error(f"Could not load bookings: {e}")

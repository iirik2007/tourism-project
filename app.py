import base64
import hashlib
import io
import os
import uuid

import mysql.connector
import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

st.set_page_config(
    page_title="Tourist Trips & Groups Management",
    page_icon="✈️",
    layout="wide",
)

# 3D Page Styling & Interactivity
st.markdown(
    """
    <style>
        .stApp {
            direction: ltr;
            text-align: left;
        }

        /* 3D Parallax & Interactive Stage */
        @media (min-width: 992px) {
            /* Hero 3D Stage */
            .hero-3d-stage {
                perspective: 1200px;
                background: linear-gradient(135deg, #102141 0%, #1d3f73 55%, #125c70 100%);
                border: 1px solid rgba(198, 160, 62, 0.45);
                border-radius: 22px;
                padding: 26px 32px;
                margin-bottom: 20px;
                box-shadow: 0 24px 50px rgba(16, 33, 65, 0.28);
                transform-style: preserve-3d;
                transition: transform 0.4s cubic-bezier(0.25, 1, 0.5, 1), box-shadow 0.4s ease;
                position: relative;
                overflow: hidden;
            }
            .hero-3d-stage:hover {
                transform: rotateX(4deg) rotateY(-3deg) translateY(-5px);
                box-shadow: 0 32px 64px rgba(16, 33, 65, 0.42);
            }
            .hero-3d-badge {
                display: inline-block;
                background: rgba(198, 160, 62, 0.2);
                color: #f6d57a;
                border: 1px solid rgba(198, 160, 62, 0.55);
                border-radius: 999px;
                padding: 4px 14px;
                font-size: 0.85rem;
                font-weight: 700;
                letter-spacing: 0.04em;
                margin-bottom: 10px;
                transform: translateZ(15px);
            }
            .hero-3d-title {
                color: #ffffff;
                font-size: 2rem;
                font-weight: 800;
                margin: 0 0 6px 0;
                transform: translateZ(30px);
                text-shadow: 0 4px 12px rgba(0,0,0,0.4);
            }
            .hero-3d-sub {
                color: #dbeafe;
                font-size: 1.02rem;
                margin: 0;
                transform: translateZ(20px);
            }
            .hero-3d-cube {
                position: absolute;
                right: 36px;
                top: 50%;
                width: 84px;
                height: 84px;
                margin-top: -42px;
                border-radius: 18px;
                background: linear-gradient(145deg, rgba(198, 160, 62, 0.9), rgba(255, 255, 255, 0.18));
                transform: rotateX(24deg) rotateY(-28deg) translateZ(40px);
                box-shadow: -12px 14px 28px rgba(0, 0, 0, 0.35);
                animation: float3d 5s ease-in-out infinite;
            }
            @keyframes float3d {
                0%, 100% { transform: translateY(0px) rotateX(24deg) rotateY(-28deg) translateZ(40px); }
                50% { transform: translateY(-10px) rotateX(32deg) rotateY(-14deg) translateZ(40px); }
            }

            /* Trips Cards 3D Tilt */
            div[data-testid="stVerticalBlockBorderWrapper"] {
                perspective: 1100px;
                transition: transform 0.35s cubic-bezier(0.25, 1, 0.5, 1), box-shadow 0.35s ease;
                border-radius: 18px !important;
            }
            div[data-testid="stVerticalBlockBorderWrapper"]:hover {
                transform: translateY(-8px) rotateX(2.5deg) rotateY(-1.5deg);
                box-shadow: 0 24px 44px rgba(16, 33, 65, 0.18);
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "11452007")
UPLOAD_DIR = "trip_images"
LOGIN_BG_PATH = "login_bg.jpg.jpe"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_base64_image(image_path: str) -> str | None:
    candidates = [
        image_path,
        os.path.join(os.path.dirname(__file__), image_path) if "__file__" in globals() else image_path,
        os.path.join("assets", os.path.basename(image_path)),
        "login_bg.jpg.jpeg",
        "login_bg.jpg",
    ]
    for path in candidates:
        if path and os.path.exists(path):
            with open(path, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    return None


def apply_login_background(image_path: str = LOGIN_BG_PATH) -> bool:
    b64 = get_base64_image(image_path)
    if not b64:
        st.markdown(
            """
            <style>
                .stApp,
                [data-testid="stAppViewContainer"],
                [data-testid="stAppViewContainer"] > .main,
                .block-container {
                    background-color: transparent !important;
                }
                [data-testid="stAppViewContainer"] {
                    background:
                        radial-gradient(circle at 75% 22%, rgba(255, 166, 54, 0.34), transparent 45%),
                        radial-gradient(circle at 20% 80%, rgba(18, 92, 112, 0.42), transparent 50%),
                        linear-gradient(155deg, #091326 0%, #102141 48%, #281b29 100%) !important;
                    background-attachment: fixed !important;
                    perspective: 1400px;
                    overflow-x: hidden;
                }
                [data-testid="stHeader"] {
                    background: transparent !important;
                }
                @media (min-width: 992px) {
                    [data-testid="stAppViewContainer"]::before {
                        content: "";
                        position: fixed;
                        inset: -12% -12%;
                        pointer-events: none;
                        z-index: 0;
                        background:
                            repeating-linear-gradient(
                                90deg,
                                transparent 0,
                                transparent 94px,
                                rgba(246, 213, 122, 0.08) 95px,
                                rgba(246, 213, 122, 0.08) 97px
                            ),
                            conic-gradient(
                                from 210deg at 50% 18%,
                                transparent 0deg,
                                rgba(255, 179, 71, 0.14) 24deg,
                                transparent 52deg
                            );
                        transform: rotateX(58deg) translateY(18%);
                        transform-origin: center bottom;
                        animation: runwayDrift3d 12s ease-in-out infinite alternate;
                    }
                    @keyframes runwayDrift3d {
                        0% { transform: rotateX(58deg) translateY(18%) translateZ(-40px); }
                        100% { transform: rotateX(62deg) translateY(12%) translateZ(20px); }
                    }
                }
                section[data-testid="stSidebar"] > div {
                    background: rgba(16, 33, 65, 0.88) !important;
                    backdrop-filter: blur(12px);
                    border-right: 1px solid rgba(198, 160, 62, 0.35);
                }
                section[data-testid="stSidebar"] * {
                    color: #f8fafc !important;
                }
                div[data-testid="stForm"] {
                    background: rgba(16, 33, 65, 0.82) !important;
                    backdrop-filter: blur(14px);
                    border: 1px solid rgba(198, 160, 62, 0.55) !important;
                    border-radius: 20px !important;
                    padding: 22px !important;
                    box-shadow: 0 28px 60px rgba(0, 0, 0, 0.45);
                }
                .login-hero-card {
                    background: rgba(16, 33, 65, 0.76);
                    border: 1px solid rgba(198, 160, 62, 0.5);
                    border-radius: 22px;
                    padding: 28px;
                    color: #ffffff;
                    backdrop-filter: blur(12px);
                    margin-bottom: 20px;
                    box-shadow: 0 24px 52px rgba(0, 0, 0, 0.38);
                }
            </style>
            """,
            unsafe_allow_html=True,
        )
        return False

    ext = os.path.splitext(image_path)[1].lower()
    mime = "image/png" if ext == ".png" else ("image/webp" if ext == ".webp" else "image/jpeg")

    st.markdown(
        f"""
        <style>
            .stApp,
            [data-testid="stAppViewContainer"],
            [data-testid="stAppViewContainer"] > .main,
            .block-container {{
                background-color: transparent !important;
            }}
            [data-testid="stAppViewContainer"] {{
                background-image:
                    linear-gradient(rgba(10, 18, 34, 0.48), rgba(10, 18, 34, 0.68)),
                    url("data:{mime};base64,{b64}") !important;
                background-size: cover !important;
                background-position: center !important;
                background-attachment: fixed !important;
                background-repeat: no-repeat !important;
                perspective: 1500px;
                transform-style: preserve-3d;
            }}
            [data-testid="stHeader"] {{
                background: transparent !important;
            }}
            section[data-testid="stSidebar"] > div {{
                background: rgba(16, 33, 65, 0.88) !important;
                backdrop-filter: blur(12px);
                border-right: 1px solid rgba(198, 160, 62, 0.35);
            }}
            section[data-testid="stSidebar"] * {{
                color: #f8fafc !important;
            }}
            div[data-testid="stForm"] {{
                background: rgba(16, 33, 65, 0.78) !important;
                backdrop-filter: blur(14px);
                border: 1px solid rgba(198, 160, 62, 0.55) !important;
                border-radius: 20px !important;
                padding: 24px !important;
                box-shadow: 0 30px 60px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(198, 160, 62, 0.25);
                transform: translateZ(35px);
                transition: transform 0.4s ease, box-shadow 0.4s ease;
            }}
            div[data-testid="stForm"]:hover {{
                transform: translateZ(50px) rotateX(1deg);
                box-shadow: 0 40px 80px rgba(0, 0, 0, 0.55), 0 0 15px rgba(198, 160, 62, 0.4);
            }}
            .login-hero-card {{
                background: rgba(16, 33, 65, 0.75);
                border: 1px solid rgba(198, 160, 62, 0.5);
                border-radius: 22px;
                padding: 32px;
                color: #ffffff;
                backdrop-filter: blur(12px);
                margin-bottom: 24px;
                box-shadow: 0 25px 55px rgba(0, 0, 0, 0.4);
                transform: translateZ(25px);
                transition: transform 0.4s ease;
            }}
            @media (min-width: 992px) {{
                .login-hero-card:hover {{
                    transform: translateZ(40px) translateY(-3px) rotateX(2deg);
                }}
                [data-testid="stAppViewContainer"]::after {{
                    content: "";
                    position: fixed;
                    inset: 0;
                    pointer-events: none;
                    background: radial-gradient(circle at 50% 45%, rgba(246, 213, 122, 0.08), transparent 60%);
                    animation: bgPulse3d 7s ease-in-out infinite alternate;
                }}
                @keyframes bgPulse3d {{
                    0% {{ transform: scale(1) translateZ(0px); }}
                    100% {{ transform: scale(1.04) translateZ(30px); }}
                }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    return True


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


NAVY = (16, 33, 65)
GOLD = (198, 160, 62)
CREAM = (250, 247, 240)
GREY = (108, 117, 133)
INK = (24, 30, 44)


def _font(size: int, bold: bool = False):
    names = ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"] if bold else ["DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
    dirs = [
        "/usr/share/fonts/truetype/dejavu/",
        "/usr/share/fonts/truetype/liberation/",
        "/usr/share/fonts/truetype/liberation2/",
        "/usr/share/fonts/",
    ]
    for d in dirs:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _fit(d, text, font, max_w):
    if d.textlength(text, font=font) <= max_w:
        return text
    while text and d.textlength(text + "…", font=font) > max_w:
        text = text[:-1]
    return text + "…"


def build_ticket_image(t: dict) -> bytes:
    W, H = 1000, 480
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([(16, 16), (W - 16, H - 16)], radius=30, fill=CREAM, outline=NAVY, width=3)
    d.rounded_rectangle([(16, 16), (W - 16, 118)], radius=30, fill=NAVY)
    d.rectangle([(16, 88), (W - 16, 118)], fill=NAVY)

    d.text((52, 40), "TOURISM TRIPS", font=_font(34, True), fill=GOLD)
    d.text((52, 84), "OFFICIAL E-TICKET", font=_font(15), fill=(226, 232, 240))
    right = "CONFIRMED" if str(t.get("status", "Confirmed")).lower().startswith("conf") else str(t.get("status", ""))
    f = _font(16, True)
    tw = d.textlength(right, font=f)
    d.rounded_rectangle([(W - 52 - tw - 30, 50), (W - 52, 84)], radius=17, fill=GOLD)
    d.text((W - 52 - tw - 15, 57), right, font=f, fill=NAVY)

    px = 690
    for y in range(140, H - 30, 18):
        d.line([(px, y), (px, y + 9)], fill=(200, 195, 185), width=3)
    for cy in (16, H - 16):
        d.ellipse([(px - 16, cy - 16), (px + 16, cy + 16)], fill="white", outline=NAVY, width=3)

    lx, rx = 52, 380
    d.text((lx, 148), "TRAVELER", font=_font(13, True), fill=GREY)
    d.text((lx, 170), _fit(d, str(t.get("name", "")), _font(32, True), px - lx - 40), font=_font(32, True), fill=INK)

    d.text((lx, 252), "DESTINATION", font=_font(13, True), fill=GREY)
    d.text((lx, 274), _fit(d, str(t.get("destination", "")), _font(26, True), rx - lx - 24), font=_font(26, True), fill=NAVY)
    d.text((rx, 252), "DATE", font=_font(13, True), fill=GREY)
    d.text((rx, 274), str(t.get("trip_date", "")), font=_font(24, True), fill=INK)

    d.text((lx, 348), "SEATS", font=_font(13, True), fill=GREY)
    d.text((lx, 370), str(t.get("seats", 1)), font=_font(22, True), fill=INK)
    d.text((rx, 356), _fit(d, str(t.get("trip_title", "")), _font(17), px - rx - 30), font=_font(17), fill=GREY)

    d.text((730, 150), "TOTAL PAID", font=_font(13, True), fill=GREY)
    d.text((730, 172), f"${float(t.get('total_price', 0)):,.2f}", font=_font(36, True), fill=NAVY)
    d.text((730, 250), "BOOKING NO.", font=_font(13, True), fill=GREY)
    d.text((730, 272), f"#{t.get('booking_id', '')}", font=_font(26, True), fill=INK)
    d.text((730, 340), "PRESENT THIS TICKET", font=_font(13), fill=GREY)
    d.text((730, 360), "AT BOARDING", font=_font(13), fill=GREY)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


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


def register_user(name: str, phone: str, password: str):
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


def create_booking(user: dict, trip: dict, seats_booked: int):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT available_seats, price FROM trips WHERE id = %s", (trip["id"],))
        row = cursor.fetchone()
        if not row:
            return False, "Trip not found.", None
        current_seats, unit_price = int(row[0]), float(row[1])
        if seats_booked > current_seats:
            return False, f"Only {current_seats} seat(s) available.", None

        total_price = seats_booked * unit_price
        cursor.execute(
            """
            INSERT INTO bookings (user_id, trip_id, seats_booked, total_price, status)
            VALUES (%s, %s, %s, %s, 'Confirmed')
            """,
            (user["id"], trip["id"], seats_booked, total_price),
        )
        booking_id = cursor.lastrowid
        cursor.execute(
            "UPDATE trips SET available_seats = available_seats - %s WHERE id = %s",
            (seats_booked, trip["id"]),
        )
        conn.commit()

        ticket = {
            "name": user.get("name", ""),
            "destination": trip["destination"],
            "trip_title": trip["title"],
            "trip_date": str(trip["trip_date"]),
            "seats": seats_booked,
            "total_price": total_price,
            "booking_id": booking_id,
            "status": "Confirmed",
        }
        return True, f"Booking confirmed! Total: ${total_price:.2f}", ticket
    except mysql.connector.Error as err:
        conn.rollback()
        return False, f"Booking failed: {err}", None
    finally:
        cursor.close()
        conn.close()


def get_user_bookings(user_id: int) -> list[dict]:
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT
                b.id AS booking_id,
                b.seats_booked,
                b.total_price,
                b.status,
                b.created_at,
                t.title AS trip_title,
                t.destination,
                t.trip_date
            FROM bookings b
            JOIN trips t ON b.trip_id = t.id
            WHERE b.user_id = %s
            ORDER BY b.created_at DESC
            """,
            (user_id,),
        )
        return cursor.fetchall()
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


if "user" not in st.session_state:
    st.session_state.user = None
if "admin_authenticated" not in st.session_state:
    st.session_state.admin_authenticated = False

try:
    init_database()
except Exception as e:
    st.error(f"Database connection error: {e}")
    st.stop()

bg_loaded = False
if not st.session_state.user:
    bg_loaded = apply_login_background(LOGIN_BG_PATH)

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
    page = st.radio("Pages", ["Trips & Booking", "My Bookings", "Admin Panel"])

if page == "Trips & Booking":
    if not st.session_state.user:
        st.markdown(
            """
            <div class="login-hero-card">
                <div class="hero-3d-badge">WELCOME ABOARD</div>
                <h1 style="margin:0 0 8px 0; font-size: 2.2rem; text-shadow: 0 4px 10px rgba(0,0,0,0.5);">✈️ Tourist Trips & Groups Management</h1>
                <p style="margin:0;color:#e2e8f0; font-size: 1.1rem;">
                    Sign in or create an account from the sidebar to book upcoming group trips and download your e-ticket.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div class="hero-3d-stage">
                <div class="hero-3d-badge">AIVEN MYSQL • SHA-256 • E-TICKETS</div>
                <div class="hero-3d-title">🌍 Available Tourist Trips</div>
                <p class="hero-3d-sub">Browse upcoming group trips, view photos, and book your seats in real time.</p>
                <div class="hero-3d-cube"></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if st.session_state.get("last_ticket"):
        ticket = st.session_state["last_ticket"]
        st.success("Your booking is confirmed. Here is your ticket.")
        ticket_png = build_ticket_image(ticket)
        col_ticket, col_side = st.columns([3, 1])
        with col_ticket:
            st.image(ticket_png, use_container_width=True)
        with col_side:
            st.download_button(
                "⬇️ Download ticket",
                data=ticket_png,
                file_name=f"ticket_{ticket['booking_id']}.png",
                mime="image/png",
                use_container_width=True,
            )
            if st.button("Close ticket", use_container_width=True):
                st.session_state.pop("last_ticket", None)
                st.rerun()
        st.divider()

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
                            ok, msg, ticket = create_booking(
                                st.session_state.user, trip, int(seats_to_book)
                            )
                            if ok:
                                st.session_state["last_ticket"] = ticket
                                st.rerun()
                            else:
                                st.error(msg)

elif page == "My Bookings":
    st.title("🎟️ My Bookings")
    if not st.session_state.user:
        st.info("Please sign in from the sidebar to view your bookings and tickets.")
    else:
        user_bookings = get_user_bookings(st.session_state.user["id"])
        if not user_bookings:
            st.info("You have no bookings yet.")
        else:
            for b in user_bookings:
                with st.container(border=True):
                    c1, c2 = st.columns([3, 1])
                    with c1:
                        st.subheader(f"{b['trip_title']} — {b['destination']}")
                        st.write(f"**Booking ID:** #{b['booking_id']}  |  **Date:** {b['trip_date']}")
                        st.write(f"**Seats:** {b['seats_booked']}  |  **Total:** ${float(b['total_price']):.2f}  |  **Status:** {b['status']}")
                    with c2:
                        ticket_data = {
                            "name": st.session_state.user["name"],
                            "destination": b["destination"],
                            "trip_title": b["trip_title"],
                            "trip_date": str(b["trip_date"]),
                            "seats": b["seats_booked"],
                            "total_price": b["total_price"],
                            "booking_id": b["booking_id"],
                            "status": b["status"],
                        }
                        png_bytes = build_ticket_image(ticket_data)
                        st.download_button(
                            "⬇️ Ticket PNG",
                            data=png_bytes,
                            file_name=f"ticket_{b['booking_id']}.png",
                            mime="image/png",
                            key=f"dl_ticket_{b['booking_id']}",
                            use_container_width=True,
                        )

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

import os
import hashlib
import pandas as pd
import streamlit as st
import mysql.connector

st.set_page_config(
    page_title="Tourist Trips & Groups Management",
    page_icon="✈️",
    layout="wide",
)

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "iirik2007")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def get_connection():
    if "mysql" in st.secrets:
        cfg = st.secrets["mysql"]
        return mysql.connector.connect(
            host=cfg["host"],
            port=int(cfg["port"]),
            database=cfg["database"],
            user=cfg["user"],
            password=cfg["password"],
            ssl_disabled=False,
        )
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", 3306)),
        database=os.environ.get("DB_NAME", "tourism_db"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        ssl_disabled=False,
    )


def ensure_schema():
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # التأكد من وجود عمود image_url في جدول trips
        cursor.execute("SHOW COLUMNS FROM trips LIKE 'image_url';")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE trips ADD COLUMN image_url TEXT;")

        # التأكد من وجود جدول users لتسجيل الدخول والحسابات
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                phone VARCHAR(20) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
    except mysql.connector.Error as err:
        st.warning(f"تعذر التحقق من بنية الجداول تلقائياً: {err}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def register_user(name: str, phone: str, password: str) -> tuple[bool, str]:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE phone = %s;", (phone.strip(),))
        if cursor.fetchone():
            return False, "رقم الهاتف مسجّل مسبقاً."

        cursor.execute(
            "INSERT INTO users (name, phone, password) VALUES (%s, %s, %s);",
            (name.strip(), phone.strip(), hash_password(password)),
        )
        conn.commit()
        return True, "تم إنشاء الحساب بنجاح! يمكنك تسجيل الدخول الآن."
    except mysql.connector.Error as err:
        return False, f"حدث خطأ أثناء إنشاء الحساب: {err}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def login_user(phone: str, password: str) -> dict | None:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, phone, password FROM users WHERE phone = %s;",
            (phone.strip(),),
        )
        user = cursor.fetchone()
        if not user:
            return None

        hashed = hash_password(password)
        # دعم الحسابات المشفرة بـ SHA-256 أو النص المباشر إن وُجدت قديماً
        if user["password"] == hashed or user["password"] == password:
            return {"id": user["id"], "name": user["name"], "phone": user["phone"]}
        return None
    except mysql.connector.Error as err:
        st.error(f"خطأ أثناء تسجيل الدخول: {err}")
        return None
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def fetch_trips() -> pd.DataFrame:
    conn = None
    try:
        conn = get_connection()
        query = "SELECT * FROM trips;"
        return pd.read_sql(query, conn)
    except Exception as err:
        st.error(f"تعذر جلب الرحلات: {err}")
        return pd.DataFrame()
    finally:
        if conn:
            conn.close()


def add_trip(title: str, destination: str, price: float, seats: int, image_url: str) -> bool:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO trips (title, destination, price, seats, image_url)
            VALUES (%s, %s, %s, %s, %s);
            """,
            (title, destination, price, seats, image_url.strip() or None),
        )
        conn.commit()
        return True
    except mysql.connector.Error as err:
        st.error(f"خطأ أثناء إضافة الرحلة: {err}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def update_trip_image(trip_id, image_url: str) -> bool:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE trips SET image_url = %s WHERE id = %s;",
            (image_url.strip() or None, trip_id),
        )
        conn.commit()
        return True
    except mysql.connector.Error as err:
        st.error(f"خطأ أثناء تحديث صورة الرحلة: {err}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def create_booking(trip_id, user_id: int, seats_booked: int) -> tuple[bool, str]:
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT seats FROM trips WHERE id = %s;", (trip_id,))
        trip = cursor.fetchone()
        if not trip:
            return False, "الرحلة غير موجودة."

        available_seats = int(trip.get("seats", 0))
        if seats_booked <= 0 or seats_booked > available_seats:
            return False, f"عدد المقاعد المتاحة حالياً هو {available_seats} فقط."

        # إنشاء جدول bookings إذا لم يكن موجوداً
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                trip_id INT NOT NULL,
                user_id INT NOT NULL,
                seats_booked INT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cursor.execute(
            "INSERT INTO bookings (trip_id, user_id, seats_booked) VALUES (%s, %s, %s);",
            (trip_id, user_id, seats_booked),
        )
        cursor.execute(
            "UPDATE trips SET seats = seats - %s WHERE id = %s;",
            (seats_booked, trip_id),
        )
        conn.commit()
        return True, "تم تأكيد الحجز بنجاح!"
    except mysql.connector.Error as err:
        if conn:
            conn.rollback()
        return False, f"تعذر إتمام الحجز: {err}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# تهيئة حالة الجلسة
if "user" not in st.session_state:
    st.session_state.user = None
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False

ensure_schema()

st.title("✈️ Tourist Trips & Groups Management")

# الشريط الجانبي للحسابات والتنقل
with st.sidebar:
    st.header("الحساب والتنقل")

    if st.session_state.user:
        st.success(f"مرحباً: {st.session_state.user['name']} ({st.session_state.user['phone']})")
        if st.button("تسجيل الخروج"):
            st.session_state.user = None
            st.rerun()
    else:
        auth_mode = st.radio("اختر:", ["تسجيل الدخول", "إنشاء حساب جديد"])
        if auth_mode == "تسجيل الدخول":
            with st.form("login_form"):
                phone_in = st.text_input("رقم الهاتف")
                pass_in = st.text_input("كلمة المرور", type="password")
                submitted = st.form_submit_button("دخول")
                if submitted:
                    if not phone_in.strip() or not pass_in:
                        st.error("أدخل رقم الهاتف وكلمة المرور.")
                    else:
                        user_data = login_user(phone_in, pass_in)
                        if user_data:
                            st.session_state.user = user_data
                            st.success("تم تسجيل الدخول بنجاح.")
                            st.rerun()
                        else:
                            st.error("رقم الهاتف أو كلمة المرور غير صحيحة.")
        else:
            with st.form("register_form"):
                name_reg = st.text_input("الاسم الكامل")
                phone_reg = st.text_input("رقم الهاتف")
                pass_reg = st.text_input("كلمة المرور", type="password")
                submitted_reg = st.form_submit_button("إنشاء حساب")
                if submitted_reg:
                    if not name_reg.strip() or not phone_reg.strip() or not pass_reg:
                        st.error("يرجى ملء جميع الحقول.")
                    else:
                        ok, msg = register_user(name_reg, phone_reg, pass_reg)
                        if ok:
                            st.success(msg)
                        else:
                            st.error(msg)

    st.divider()
    page = st.radio("الصفحات", ["الرحلات والحجز", "لوحة التحكم (أدمن)"])

# الصفحة الرئيسية: عرض الرحلات بالصور والحجز
if page == "الرحلات والحجز":
    st.subheader("الرحلات المتاحة")
    df_trips = fetch_trips()

    if df_trips.empty:
        st.info("لا توجد رحلات متاحة حالياً.")
    else:
        for _, row in df_trips.iterrows():
            col_img, col_info = st.columns([1, 2])

            with col_img:
                img_url = row.get("image_url")
                if pd.notna(img_url) and str(img_url).strip():
                    try:
                        st.image(str(img_url).strip(), use_container_width=True)
                    except Exception:
                        st.caption("تعذر تحميل الصورة من الرابط.")
                else:
                    st.caption("لا توجد صورة مضافة لهذه الرحلة.")

            with col_info:
                title = row.get("title") or row.get("name") or f"رحلة #{row.get('id')}"
                destination = row.get("destination", "غير محدد")
                price = row.get("price", "غير محدد")
                seats = int(row.get("seats", 0)) if pd.notna(row.get("seats")) else 0

                st.markdown(f"### {title}")
                st.write(f"**الوجهة:** {destination} | **السعر:** {price} | **المقاعد المتاحة:** {seats}")

                if st.session_state.user:
                    if seats > 0:
                        with st.form(f"book_form_{row.get('id')}"):
                            qty = st.number_input(
                                "عدد المقاعد المطلوبة",
                                min_value=1,
                                max_value=seats,
                                value=1,
                                step=1,
                            )
                            book_btn = st.form_submit_button("احجز الآن")
                            if book_btn:
                                ok, msg = create_booking(
                                    row.get("id"), st.session_state.user["id"], int(qty)
                                )
                                if ok:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                    else:
                        st.warning("اكتملت مقاعد هذه الرحلة.")
                else:
                    st.info("سجّل الدخول برقم الهاتف وكلمة المرور من القائمة الجانبية لإتمام الحجز.")

            st.divider()

# صفحة الأدمن: إضافة رحلة بصورة وتحديث صور الرحلات
elif page == "لوحة التحكم (أدمن)":
    st.subheader("لوحة تحكم الأدمن")

    if not st.session_state.is_admin:
        admin_pass = st.text_input("أدخل كلمة مرور الأدمن", type="password")
        if st.button("تأكيد دخول الأدمن"):
            if admin_pass == ADMIN_PASSWORD:
                st.session_state.is_admin = True
                st.rerun()
            else:
                st.error("كلمة مرور الأدمن غير صحيحة.")
    else:
        if st.button("خروج من وضع الأدمن"):
            st.session_state.is_admin = False
            st.rerun()

        st.markdown("#### إضافة رحلة جديدة")
        with st.form("add_trip_form"):
            t_title = st.text_input("اسم الرحلة")
            t_dest = st.text_input("الوجهة")
            t_price = st.number_input("السعر", min_value=0.0, step=50.0)
            t_seats = st.number_input("عدد المقاعد", min_value=1, value=20, step=1)
            t_img = st.text_input("رابط صورة الرحلة (Image URL - اختياري)")
            add_btn = st.form_submit_button("إضافة الرحلة")
            if add_btn:
                if not t_title.strip() or not t_dest.strip():
                    st.error("يرجى إدخال اسم الرحلة والوجهة.")
                else:
                    if add_trip(t_title.strip(), t_dest.strip(), float(t_price), int(t_seats), t_img):
                        st.success("تمت إضافة الرحلة بنجاح.")
                        st.rerun()

        st.divider()
        st.markdown("#### تحديث صورة رحلة حالية")
        df_trips = fetch_trips()
        if not df_trips.empty and "id" in df_trips.columns:
            trip_options = {
                f"{r.get('id')} - {r.get('title', 'رحلة')}": r.get("id")
                for _, r in df_trips.iterrows()
            }
            selected_label = st.selectbox("اختر الرحلة", list(trip_options.keys()))
            selected_id = trip_options[selected_label]
            current_row = df_trips[df_trips["id"] == selected_id].iloc[0]
            current_url = "" if pd.isna(current_row.get("image_url")) else str(current_row.get("image_url"))

            new_url = st.text_input("رابط الصورة الجديد", value=current_url)
            if st.button("حفظ رابط الصورة"):
                if update_trip_image(selected_id, new_url):
                    st.success("تم تحديث رابط الصورة بنجاح.")
                    st.rerun()

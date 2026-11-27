import streamlit as st
import mysql.connector
import pandas as pd

st.set_page_config(page_title="Tourism Trips & Groups Management", page_icon="✈️", layout="wide")

# كلمة المرور الخاصة بلوحة التحكم (تقدر تغيرها من هنا)
ADMIN_PASSWORD = "iirik2007"

def get_connection():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        database=os.environ.get("DB_NAME", "tourism_db"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", "")
    )
```[span_1](start_span)[span_1](end_span)

---

### 2. اللي هتكتبه مكانه
انسخ الكود ده وحطه مكان الأسطر اللي مسحتها:
```python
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
    )


st.title("✈️ Tourism Trips & Groups Management System")
st.markdown("### Online Booking & Management Portal")

menu = st.sidebar.selectbox("Navigation Menu", ["Client Booking Portal", "Admin Dashboard"])

# ---------------- 1. بوابة حجز العميل (Client Portal) ----------------
if menu == "Client Booking Portal":
    st.header("🌟 Available Trips & Live Vacancies")
    st.markdown("Browse our trips, check remaining available spots, and book instantly!")

    try:
        conn = get_connection()
        cursor = conn.cursor()

        # استعلام لحساب الأماكن المحجوزة والمتبقية لكل رحلة
        query = """
            SELECT t.TripID, t.TripName, t.Destination, t.StartDate, t.EndDate, t.Price, t.MaxCapacity,
                   COALESCE(SUM(b.NumberOfPersons), 0) as BookedPersons
            FROM trips t
            LEFT JOIN bookings b ON t.TripID = b.TripID
            GROUP BY t.TripID
        """
        cursor.execute(query)
        trips = cursor.fetchall()

        if not trips:
            st.warning("No trips available at the moment!")
        else:
            trip_list = []
            for row in trips:
                trip_id, name, dest, start, end, price, max_cap, booked = row
                available_spots = max_cap - booked
                trip_list.append({
                    "ID": trip_id,
                    "Trip Name": name,
                    "Destination": dest,
                    "Start Date": start,
                    "End Date": end,
                    "Price (EGP)": price,
                    "Max Capacity": max_cap,
                    "Available Spots": max_cap if available_spots < 0 else available_spots
                })

            df = pd.DataFrame(trip_list)
            st.dataframe(df, use_container_width=True)

            st.divider()
            st.subheader("📝 Book Your Trip Now")

            with st.form("booking_form"):
                selected_id = st.selectbox("Select Trip ID", df["ID"].tolist())
                customer_name = st.text_input("Full Name")
                phone = st.text_input("Phone Number")
                user_password = st.text_input("Set Your Password", type="password")
                persons = st.number_input("Number of Persons", min_value=1, value=1)

                submit_booking = st.form_submit_button("Confirm Booking")

                if submit_booking:
                    if not customer_name or not phone or not user_password:
                        st.error("Please fill in all your details including your password!")
                    else:
                        selected_row = df[df["ID"] == selected_id].iloc[0]
                        if persons > selected_row["Available Spots"]:
                            st.error(f"Sorry! Only {selected_row['Available Spots']} spots left for this trip.")
                        else:
                            total_cost = float(selected_row["Price (EGP)"]) * persons
                            fake_email = f"{phone}@tourism.com"

                            # إضافة العميل مع كلمة المرور التي اختارها
                            cursor.execute(
                                "INSERT INTO users (FullName, Email, Phone, Password) VALUES (%s, %s, %s, %s)",
                                (customer_name, fake_email, phone, user_password))
                            customer_id = cursor.lastrowid

                            cursor.execute(
                                "INSERT INTO bookings (CustomerID, TripID, NumberOfPersons, TotalCost, Status) VALUES (%s, %s, %s, %s, %s)",
                                (customer_id, selected_id, persons, total_cost, "Confirmed"))
                            conn.commit()
                            st.success(
                                f"Booking confirmed successfully, {customer_name}! Total Cost: {total_cost} EGP.")

        cursor.close()
        conn.close()
    except Exception as e:
        st.error(f"Database error: {e}")

# ---------------- 2. لوحة تحكم المشرف (Admin Dashboard) ----------------
elif menu == "Admin Dashboard":
    st.header("🔒 Admin Security Access")

    # تسجيل الدخول الآمن للمشرف
    admin_pass_input = st.text_input("Enter Admin Password to Unlock Dashboard:", type="password")

    if admin_pass_input == ADMIN_PASSWORD:
        st.success("Access Granted! Welcome Admin.")
        st.divider()

        tab1, tab2 = st.tabs(["📋 View All Bookings & Customers", "➕ Add New Trip"])

        with tab1:
            st.subheader("Customer Bookings List")
            try:
                conn = get_connection()
                cursor = conn.cursor()
                booking_query = """
                    SELECT b.BookingID, u.FullName, u.Phone, t.TripName, b.NumberOfPersons, b.TotalCost, b.Status
                    FROM bookings b
                    JOIN users u ON b.CustomerID = u.CustomerID
                    JOIN trips t ON b.TripID = t.TripID
                """
                cursor.execute(booking_query)
                bookings = cursor.fetchall()

                if not bookings:
                    st.info("No bookings recorded yet.")
                else:
                    b_df = pd.DataFrame(bookings,
                                        columns=["Booking ID", "Customer Name", "Phone", "Trip Name", "Persons",
                                                 "Total Cost (EGP)", "Status"])
                    st.dataframe(b_df, use_container_width=True)

                cursor.close()
                conn.close()
            except Exception as e:
                st.error(f"Error loading bookings: {e}")

        with tab2:
            st.subheader("Add New Trip to Database")
            with st.form("admin_form"):
                col1, col2 = st.columns(2)
                with col1:
                    trip_name = st.text_input("Trip Name")
                    destination = st.text_input("Destination")
                    start_date = st.date_input("Start Date")
                with col2:
                    end_date = st.date_input("End Date")
                    price = st.number_input("Price (EGP)", min_value=0.0, format="%.2f")
                    max_capacity = st.number_input("Max Capacity", min_value=1, value=10)

                submit_trip = st.form_submit_button("Add Trip")

                if submit_trip:
                    if not trip_name or not destination:
                        st.error("Please fill in all trip details!")
                    else:
                        try:
                            conn = get_connection()
                            cursor = conn.cursor()
                            query = """INSERT INTO trips (TripName, Destination, StartDate, EndDate, Price, MaxCapacity) 
                                       VALUES (%s, %s, %s, %s, %s, %s)"""
                            cursor.execute(query, (trip_name, destination, str(start_date), str(end_date), price,
                                                   max_capacity))
                            conn.commit()
                            cursor.close()
                            conn.close()
                            st.success(f"Trip '{trip_name}' added successfully!")
                        except Exception as e:
                            st.error(f"Error: {e}")
    elif admin_pass_input != "":
        st.error("Incorrect Password! Access Denied.")

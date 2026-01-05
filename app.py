import streamlit as st
import sqlite3
import pandas as pd
import os
from datetime import datetime

# --- הגדרות בסיס ---
YOUR_PHONE = "972501234567"  # חובה לשנות למספר שלך (פורמט: 972 ומשם המספר ללא 0)
ADMIN_PASSWORD = "1234"      # סיסמה לכניסה לעמוד הניהול

if not os.path.exists("images"):
    os.makedirs("images")

# חיבור לבסיס נתונים
conn = sqlite3.connect('business_pro_v3.db', check_same_thread=False)
c = conn.cursor()

# יצירת טבלאות
c.execute('''CREATE TABLE IF NOT EXISTS inventory 
             (id INTEGER PRIMARY KEY, name TEXT, price REAL, stock INTEGER, image_path TEXT)''')
c.execute('''CREATE TABLE IF NOT EXISTS orders 
             (id INTEGER PRIMARY KEY, product_name TEXT, quantity INTEGER, price REAL, date TEXT)''')
conn.commit()

# אתחול עגלת קניות בזיכרון
if 'cart' not in st.session_state:
    st.session_state.cart = []

# --- עיצוב ממשק ---
st.set_page_config(page_title="החנות הדיגיטלית שלי", layout="wide")

st.sidebar.title("🏪 תפריט")
page = st.sidebar.selectbox("עבור אל:", ["🛒 חנות וקטלוג", "🔐 ניהול מלאי (מנהל בלבד)"])

# --- עמוד חנות (לקוחות) ---
if page == "🛒 חנות וקטלוג":
    st.title("ברוכים הבאים לחנות שלנו! ✨")
    
    # תצוגת עגלה בסרגל הצדי
    with st.sidebar:
        st.header("🛒 סל הקניות")
        if not st.session_state.cart:
            st.write("הסל שלך ריק.")
        else:
            total = 0
            for item in st.session_state.cart:
                st.write(f"- {item['name']}: {item['price']} ש''ח")
                total += item['price']
            st.write("---")
            st.subheader(f"סה''כ: {total} ש''ח")
            if st.button("נקה סל 🗑️"):
                st.session_state.cart = []
                st.rerun()

    # הצגת מוצרים
    items = pd.read_sql_query('SELECT * FROM inventory', conn)
    if items.empty:
        st.info("כרגע אין מוצרים במלאי, חזרו בקרוב!")
    else:
        cols = st.columns(3)
        for index, row in items.iterrows():
            with cols[index % 3]:
                if row['image_path'] and os.path.exists(row['image_path']):
                    st.image(row['image_path'], use_container_width=True)
                st.subheader(row['name'])
                st.write(f"מחיר: **{row['price']} ש''ח**")
                
                if row['stock'] > 0:
                    if st.button(f"הוסף לסל ➕", key=f"btn_{row['id']}"):
                        st.session_state.cart.append({'name': row['name'], 'price': row['price'], 'id': row['id']})
                        st.toast(f"{row['name']} נוסף לסל!")
                        st.rerun()
                else:
                    st.error("אזל מהמלאי")

    # כפתור תשלום
    if st.session_state.cart:
        st.write("---")
        if st.button("✅ סיים הזמנה ושלח ב-WhatsApp"):
            items_text = "\n".join([f"- {i['name']} ({i['price']} ש''ח)" for i in st.session_state.cart])
            total_price = sum(i['price'] for i in st.session_state.cart)
            msg = f"שלום! אני רוצה להזמין:\n{items_text}\n\nסה''כ: {total_price} ש''ח."
            url = f"https://wa.me/{YOUR_PHONE}?text={msg.replace(' ', '%20').replace('\n', '%0A')}"
            
            # עדכון מלאי
            for i in st.session_state.cart:
                c.execute('UPDATE inventory SET stock = stock - 1 WHERE id = ?', (i['id'],))
                c.execute('INSERT INTO orders (product_name, quantity, price, date) VALUES (?, 1, ?, ?)', 
                          (i['name'], i['price'], datetime.now().strftime("%Y-%m-%d %H:%M")))
            conn.commit()
            st.session_state.cart = [] # איפוס סל
            st.markdown(f'<a href="{url}" target="_blank">לחץ כאן למעבר לווטסאפ לתשלום</a>', unsafe_allow_html=True)
            st.success("ההזמנה נרשמה! עברו לווטסאפ לסיום.")

# --- עמוד ניהול ---
else:
    st.title("🔑 אזור ניהול מערכת")
    pwd = st.sidebar.text_input("סיסמה", type="password")
    if pwd == ADMIN_PASSWORD:
        tab1, tab2 = st.tabs(["ניהול מלאי", "הוספת מוצר"])
        
        with tab1:
            st.subheader("מצב המלאי")
            inventory_df = pd.read_sql_query('SELECT * FROM inventory', conn)
            st.dataframe(inventory_df)
            
        with tab2:
            st.subheader("מוצר חדש")
            n = st.text_input("שם מוצר")
            p = st.number_input("מחיר", min_value=0.0)
            s = st.number_input("כמות", min_value=0)
            f = st.file_uploader("תמונה", type=['jpg', 'png'])
            if st.button("שמור"):
                img_path = ""
                if f:
                    img_path = os.path.join("images", f.name)
                    with open(img_path, "wb") as file: file.write(f.getbuffer())
                c.execute('INSERT INTO inventory (name, price, stock, image_path) VALUES (?,?,?,?)', (n, p, s, img_path))
                conn.commit()
                st.success("נוסף!")
                st.rerun()
    elif pwd != "":
        st.error("סיסמה שגויה")

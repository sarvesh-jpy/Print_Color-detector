import streamlit as st
import fitz  # PyMuPDF
from PIL import Image, ImageStat
import urllib.parse
import time

# --- 1. CONFIGURATION ---
st.set_page_config(page_title="Xerox Shop AI", page_icon="🖨️", layout="wide")

# Default Prices (Editable in Sidebar)
DEFAULT_BW_PRICE = 3.0
DEFAULT_COLOR_PRICE = 10.0

# --- 2. THE VISION ENGINE (COLOR DETECTION) ---
import numpy as np

def detect_color_pages(doc):
    bw_count = 0
    color_count = 0
    color_page_nums = []

    progress_bar = st.progress(0)
    
    for i, page in enumerate(doc):
        # 1. Get Image
        pix = page.get_pixmap(dpi=30)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # 2. Smart Math using NumPy
        img_hsv = img.convert("HSV")
        np_img = np.array(img_hsv)
        saturation = np_img[:, :, 1]
        
        # Calculate Percentage of Color
        colored_pixels = np.sum(saturation > 20) # Pixels that are definitely colored
        total_pixels = saturation.size
        coverage = colored_pixels / total_pixels
        
        # 3. THRESHOLD: Ignore color if it covers less than 1% of the page
        if coverage > 0.01: 
            color_count += 1
            color_page_nums.append(i + 1)
        else:
            bw_count += 1
            
        progress_bar.progress((i + 1) / len(doc))

    return bw_count, color_count, color_page_nums

# --- 3. WHATSAPP AUTOMATION ---
def create_whatsapp_link(phone, message):
    """Generates a deep link to open WhatsApp with a pre-filled message."""
    if not phone:
        return None
        
    # Standardize phone number (Ensure it has country code, default +91)
    clean_phone = phone.replace(" ", "").replace("-", "").replace("+", "")
    if len(clean_phone) == 10:
        clean_phone = "91" + clean_phone # Assume India if no code provided
        
    # Encode the message for URL
    encoded_message = urllib.parse.quote(message)
    return f"https://wa.me/{clean_phone}?text={encoded_message}"

# --- 4. MAIN INTERFACE ---

# Sidebar for Shop Settings
with st.sidebar:
    st.header("⚙️ Shop Settings")
    SHOP_NAME = st.text_input("Shop Name", value="Smart Xerox Point")
    price_bw = st.number_input("B/W Price (₹)", value=DEFAULT_BW_PRICE)
    price_color = st.number_input("Color Price (₹)", value=DEFAULT_COLOR_PRICE)
    
    st.divider()
    st.write("Developed with 👁️ Vision AI")

st.title(f"🖨️ {SHOP_NAME} - AI Billing")
st.markdown("---")

col1, col2 = st.columns([1, 1.5])

# LEFT COLUMN: User Inputs
with col1:
    st.subheader("1. File & Details")
    uploaded_file = st.file_uploader("Upload PDF File", type=["pdf"])
    
    st.markdown("#### Customer Details")
    customer_name = st.text_input("Customer Name", placeholder="e.g. Rahul")
    customer_phone = st.text_input("WhatsApp Number", placeholder="e.g. 9876543210")

# RIGHT COLUMN: Analysis & Actions
with col2:
    if uploaded_file:
        st.subheader("2. Analysis Report")
        
        # Run the Vision Engine
        doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
        
        # Only run scanning once to save resources
        if "scan_results" not in st.session_state or st.session_state.current_file != uploaded_file.name:
            with st.spinner("AI is analyzing pixel saturation..."):
                bw, color, color_pages = detect_color_pages(doc)
                st.session_state.scan_results = (bw, color, color_pages)
                st.session_state.current_file = uploaded_file.name
        else:
            bw, color, color_pages = st.session_state.scan_results

        # Calculate Costs
        cost_bw = bw * price_bw
        cost_color = color * price_color
        total_cost = cost_bw + cost_color
        
        # Display Visual Cards
        m1, m2, m3 = st.columns(3)
        m1.metric("⚫ B/W Pages", bw, f"₹{cost_bw:.0f}")
        m2.metric("🔴 Color Pages", color, f"₹{cost_color:.0f}")
        m3.metric("💰 TOTAL BILL", f"₹{total_cost:.0f}", "To Pay")
        
        if color > 0:
            st.caption(f"🎨 Color detected on pages: {', '.join(map(str, color_pages))}")

        st.divider()
        
        # WhatsApp Message Generation
        st.subheader("3. Send Bill")
        
        if customer_name and customer_phone:
            # Create the professional message
            bill_msg = (
                f"*INVOICE: {SHOP_NAME}*\n"
                f"Hi {customer_name}, your document is ready!\n\n"
                f"📄 *File:* {uploaded_file.name}\n"
                f"⚫ B/W Pages: {bw} x ₹{price_bw} = ₹{cost_bw:.0f}\n"
                f"🔴 Color Pages: {color} x ₹{price_color} = ₹{cost_color:.0f}\n"
                f"----------------------------\n"
                f"💰 *TOTAL AMOUNT: ₹{total_cost:.0f}*\n"
                f"----------------------------\n"
                f"Please collect your prints. Thank you!"
            )
            
            # Show Preview
            with st.expander("👁️ Message Preview"):
                st.code(bill_msg, language="markdown")
            
            # Generate Link
            wa_link = create_whatsapp_link(customer_phone, bill_msg)
            
            # The Magic Button
            st.link_button("🚀 Send Bill via WhatsApp", wa_link, type="primary", use_container_width=True)
            
        else:
            st.warning("⚠️ Enter Customer Name & Phone to generate WhatsApp Link")

    else:
        st.info("👈 Upload a PDF to start the Vision Analysis.")
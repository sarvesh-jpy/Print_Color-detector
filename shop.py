import streamlit as st
import fitz  # PyMuPDF
from PIL import Image, ImageStat
import io
import pandas as pd
import time

# --- CONFIGURATION ---
st.set_page_config(page_title="Xerox Shop AI", layout="wide")

# Shop Prices (You can change these)
PRICE_BW = 2.0      # ₹2 per page
PRICE_COLOR = 10.0  # ₹10 per page
DISCOUNT_THRESHOLD = 50 # Pages needed for discount

# --- THE AI LOGIC (COMPUTER VISION) ---

def is_page_color(page):
    """
    Analyzes a PDF page to see if it contains color.
    Technique: Converts page to an image, then checks 'Saturation'.
    """
    # 1. Render the page as an image (72 dpi is enough for detection)
    pix = page.get_pixmap(dpi=72)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    
    # 2. Convert to HSV (Hue, Saturation, Value)
    # 'Saturation' tells us how "colorful" a pixel is.
    hsv_img = img.convert("HSV")
    
    # 3. Calculate average saturation
    # Black/White/Grey has 0 saturation. Colors have high saturation.
    stat = ImageStat.Stat(hsv_img)
    avg_saturation = stat.mean[1] # Index 1 is Saturation
    
    # Threshold: If avg saturation is > 20, it's likely a color page.
    # (Adjust this number based on sensitivity)
    return avg_saturation > 20

def process_file(uploaded_file):
    """
    Scans the entire PDF page-by-page.
    """
    doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
    
    bw_count = 0
    color_count = 0
    details = []
    
    progress_bar = st.progress(0)
    status = st.empty()
    
    for i, page in enumerate(doc):
        status.text(f"Scanning Page {i+1} of {len(doc)}...")
        
        # AI Detection
        if is_page_color(page):
            color_count += 1
            details.append(f"Page {i+1}: COLOR (Found Graphics/Images)")
        else:
            bw_count += 1
            details.append(f"Page {i+1}: B/W (Text Only)")
            
        progress_bar.progress((i + 1) / len(doc))
    
    status.success("Analysis Complete!")
    return bw_count, color_count, details

# --- THE SHOP INTERFACE ---

st.title("🖨️ Xerox-Shop-AI: Smart Estimator")
st.markdown("---")

col1, col2 = st.columns([1, 2])

with col1:
    st.header("1. Upload File")
    uploaded_file = st.file_uploader("Drop Student's PDF Here", type=['pdf'])
    
    st.info(f"**Current Rates:**\n\n⚫ B/W: ₹{PRICE_BW}\n\n🔴 Color: ₹{PRICE_COLOR}")

if uploaded_file:
    with col2:
        st.header("2. AI Analysis")
        
        if st.button("Calculate Bill"):
            with st.spinner("AI is checking for color pages..."):
                bw, color, logs = process_file(uploaded_file)
                
                # Cost Calculation
                total_cost = (bw * PRICE_BW) + (color * PRICE_COLOR)
                
                # Bulk Discount Logic
                is_discount = False
                if (bw + color) > DISCOUNT_THRESHOLD:
                    total_cost = total_cost * 0.90 # 10% Discount
                    is_discount = True
                
                # --- BILL GENERATION ---
                st.success(f"✅ Scanning Finished!")
                
                # Visual Bill Card
                bill_col1, bill_col2, bill_col3 = st.columns(3)
                bill_col1.metric("⚫ B/W Pages", f"{bw}", f"₹ {bw * PRICE_BW:.2f}")
                bill_col2.metric("🔴 Color Pages", f"{color}", f"₹ {color * PRICE_COLOR:.2f}")
                bill_col3.metric("💰 TOTAL BILL", f"₹ {total_cost:.2f}", "Including Tax")
                
                if is_discount:
                    st.toast("🎉 Bulk Discount Applied (10% Off)!")
                
                # Detailed Breakdown
                with st.expander("See Page-by-Page Breakdown"):
                    st.write(logs)
                
                # Queue Simulation
                st.markdown("---")
                st.header("3. Action")
                if st.button("🖨️ Add to Print Queue"):
                    st.balloons()
                    st.success(f"Order for '{uploaded_file.name}' added to Queue #104")
                    st.sidebar.markdown(f"**QUEUE:**\n\n1. {uploaded_file.name} (₹{total_cost})")
import streamlit as st
import matplotlib.pyplot as plt
import networkx as nx
from pyvis.network import Network
import streamlit.components.v1 as components
import time
import csv
import pandas as pd
import os

# Set the page to be wide and give it a title
st.set_page_config(page_title="Data Acquisition Pipeline", layout="wide")

# Import your newly created functions!
import selenium_scraper
import requests_scraper
import serpapi_scraper

# ==========================================
# GLOBAL STATE & DATA DISCOVERY
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
data_dir = os.path.join(BASE_DIR, '..', 'data')

# Dynamically find all CSVs
csv_files = []
if os.path.exists(data_dir):
    for root, dirs, files in os.walk(data_dir):
        for file in files:
            if file.endswith('.csv') and 'reviews' not in file:
                csv_files.append(os.path.join(root, file))

# Initialize Session State
if 'active_dataset' not in st.session_state:
    st.session_state['active_dataset'] = csv_files[0] if csv_files else None

# Callback for dataset selection
def update_dataset():
    st.session_state['active_dataset'] = st.session_state['selected_dataset']

# ==========================================
# UI LAYOUT
# ==========================================
st.title("📱 Phone Data Acquisition & Analysis Dashboard")

if not csv_files:
    st.warning("No datasets found. Please run a scraper first.")
else:
    # 1. Find which file is currently saved in the Memory Box
    current_file = st.session_state['active_dataset']
    
    # 2. Find the index (position) of that file in our list
    if current_file in csv_files:
        current_index = csv_files.index(current_file)
    else:
        current_index = 0
        
    # 3. Create a simple function to clean up the file names in the dropdown
    # (So it says "noon.csv" instead of "C:/Users/data/noon.csv")
    def clean_filename(file_path):
        return os.path.basename(file_path)
        
    # 4. Show the Dropdown Menu
    st.selectbox(
        "📂 Active Dataset:", 
        options=csv_files, 
        index=current_index, 
        format_func=clean_filename, 
        key='selected_dataset', 
        on_change=update_dataset
    )

st.markdown("---")

tab1, tab2, tab3 = st.tabs(["1️⃣ Data & Scraping", "2️⃣ Network Graph", "3️⃣ 3D Point Cloud"])

# ==========================================
# TAB 1: SCRAPING & PREVIEW
# ==========================================
with tab1:
    st.subheader("Extract New Data")
    
    source = st.selectbox("Select Source to Scrape:", ["Noon", "SerpApi", "Mobizil (Reviews Only)"])
    
    if source == "Noon":
        search_term = st.text_input("Search Term", value="mobile phones")
        price_range = st.slider("Price Range (EGP)", min_value=1000, max_value=150000, value=(10000, 40000), step=1000)
        limit = st.number_input("Maximum number of products to scrape", min_value=1, max_value=100, value=5)
        scrape_reviews = st.checkbox("Scrape Reviews (via Mobizil) after finishing")
        
        if st.button("Start Scraping", type="primary"):
            with st.spinner(f"Running Noon scraping code for {limit} products... (This may take a while)"):
                try:
                    output_csv = selenium_scraper.run_noon_scraping(
                        min_price=price_range[0],
                        max_price=price_range[1],
                        search_term=search_term,
                        limit=limit
                    )
                    st.session_state['active_dataset'] = output_csv
                    st.success(f"Successfully scraped Noon data and set as active dataset!")
                    
                    if scrape_reviews:
                        with st.spinner("Now scraping reviews via Mobizil..."):
                            mobizil_output = requests_scraper.run_mobizil_scraping(csv_path=output_csv)
                            st.success(f"Successfully scraped reviews and saved to {mobizil_output}!")
                            
                except Exception as e:
                    st.error(f"An error occurred while scraping: {e}")

    elif source == "SerpApi":
        queries_str = st.text_input("Brands/Queries (comma-separated)", value="samsung phones, iphone, xiaomi phones")
        price_range = st.slider("Price Range (EGP)", min_value=1000, max_value=150000, value=(10000, 40000), step=1000)
        limit = st.number_input("Maximum number of products per query", min_value=1, max_value=100, value=20)
        
        if st.button("Start Scraping", type="primary"):
            queries = [q.strip() for q in queries_str.split(",")]
            with st.spinner(f"Running SerpApi scraping code for {len(queries)} queries..."):
                try:
                    output_csv = serpapi_scraper.run_serpapi_scraping(
                        queries=queries,
                        min_price=price_range[0],
                        max_price=price_range[1],
                        limit=limit
                    )
                    st.session_state['active_dataset'] = output_csv
                    st.success(f"Successfully scraped SerpApi data and set as active dataset!")
                except Exception as e:
                    st.error(f"An error occurred while scraping: {e}")
                    
    elif source == "Mobizil (Reviews Only)":
        st.info("Mobizil extracts reviews based on the Active Dataset.")
        if st.button("Extract Reviews for Active Dataset", type="primary"):
            if not st.session_state['active_dataset'] or not os.path.exists(st.session_state['active_dataset']):
                st.error("Active dataset is invalid.")
            else:
                with st.spinner("Running Mobizil scraping code..."):
                    try:
                        output_csv = requests_scraper.run_mobizil_scraping(csv_path=st.session_state['active_dataset'])
                        st.success(f"Successfully scraped reviews and saved to {output_csv}!")
                    except Exception as e:
                        st.error(f"An error occurred while scraping: {e}")

    # Render Beautiful Data Preview of Active Dataset
    if st.session_state.get('active_dataset') and os.path.exists(st.session_state['active_dataset']):
        st.markdown("---")
        st.subheader("📊 Active Data Preview")
        
        # SerpApi typically uses ';' while noon/mobizil use ','
        delimiter = ';' if 'serpapi' in st.session_state['active_dataset'] else ','
        df = pd.read_csv(st.session_state['active_dataset'], sep=delimiter)
        
        # --- DATA CLEANING FOR DOWNLOAD ---
        clean_df = df.drop_duplicates().copy()
        title_col_clean = 'title' if 'title' in clean_df.columns else 'name' if 'name' in clean_df.columns else None
        if title_col_clean:
            clean_df = clean_df.drop_duplicates(subset=[title_col_clean])
            clean_df = clean_df.dropna(subset=[title_col_clean])
            
        # Display High-Level Metrics
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Products (Cleaned)", len(clean_df))
        
        if 'price' in clean_df.columns:
            # Clean price string for numeric calculations
            clean_df['price_numeric'] = pd.to_numeric(clean_df['price'].astype(str).str.replace(r'[^\d.]', '', regex=True), errors='coerce')
            avg_price = clean_df['price_numeric'].mean()
            col2.metric("Average Price", f"{avg_price:,.2f} EGP" if pd.notnull(avg_price) else "N/A")
            
        if 'rating' in clean_df.columns or 'ratings' in clean_df.columns:
            rating_col = 'rating' if 'rating' in clean_df.columns else 'ratings'
            clean_df['rating_numeric'] = pd.to_numeric(clean_df[rating_col].astype(str).str.replace(r'[^\d.]', '', regex=True), errors='coerce')
            avg_rating = clean_df['rating_numeric'].mean()
            col3.metric("Average Rating", f"{avg_rating:,.1f} ⭐" if pd.notnull(avg_rating) else "N/A")
            
        st.dataframe(clean_df, use_container_width=True)
        
        # Save Button (Bypass browser downloads by saving directly to the data folder)
        if st.button("💾 Save Cleaned Data to Data Folder", type="primary"):
            try:
                save_path = os.path.join(data_dir, "cleaned_phones_data.csv")
                clean_df.to_csv(save_path, index=False)
                st.success(f"✅ Success! The clean data was saved directly to your folder at: `{save_path}`")
            except Exception as e:
                st.error(f"Failed to save file: {e}")


# ==========================================
# TAB 2: INTERACTIVE NETWORK (Pyvis)
# ==========================================
with tab2:
    st.subheader("🕸️ Interactive Network Graph")
    st.write("Visually cluster your products based on shared attributes!")
    
    active_ds = st.session_state.get('active_dataset')
    
    if not active_ds or not os.path.exists(active_ds):
        st.warning("Please select or scrape a dataset first.")
    else:
        rel_type = st.selectbox(
            "Select Relationship to Visualize:", 
            [
                "1. By Recommendations (Default web)", 
                "2. By Shared Price Range (Clustering)", 
                "3. By Shared Ratings (Clustering)"
            ]
        )
        
        delimiter = ';' if 'serpapi' in active_ds else ','
        
        with st.spinner("Building Network Graph from data..."):
            try:
                import networkx_analytics
                df = pd.read_csv(active_ds, sep=delimiter)
                net, metrics, top_deg, top_bet = networkx_analytics.build_and_analyze_network(df, rel_type)
                
                if not net:
                    st.warning("No relationship data found in this dataset for this setting.")
                else:
                    st.success(f"Network built with {metrics['nodes']} nodes and {metrics['edges']} connections!")
                    
                    st.markdown("---")
                    st.markdown("### 🧮 Graph Theory Analytics")
                    st.write("Running advanced mathematical calculations on the gained data...")
                    
                    colA, colB, colC = st.columns(3)
                    colA.metric("Network Density", f"{metrics['density']:.4f}")
                    colB.metric("Detected Communities", metrics['num_communities'])
                    colC.metric("Max Connections (Hub)", metrics['max_degree'])
                    
                    with st.expander("📊 View Top Node Analytics (Raw Data)", expanded=False):
                        c1, c2 = st.columns(2)
                        with c1:
                            st.write("**Top Hubs (Degree Centrality):**")
                            st.dataframe(pd.DataFrame(top_deg, columns=["Node", "Centrality Score"]))
                        with c2:
                            st.write("**Top Bridges (Betweenness Centrality):**")
                            st.dataframe(pd.DataFrame(top_bet, columns=["Node", "Centrality Score"]))
                            
                    st.markdown("### 🕸️ Data-Driven Network Visualization")
                    st.info("💡 **Node Size** is mathematically scaled by Degree Centrality. **Node Color** is assigned by the Community Detection algorithm.")
                    
                    path = "interactive_graph.html"
                    net.save_graph(path)
                    
                    with open(path, 'r', encoding='utf-8') as f:
                        html_string = f.read()
                    components.html(html_string, height=700)
                    
            except Exception as e:
                st.error(f"Error processing graph: {e}")

# ==========================================
# TAB 3: 3D POINT CLOUD (Matplotlib)
# ==========================================
with tab3:
    st.subheader("🌌 Interactive 3D Point Cloud Analysis")
    st.write("Extracting meaningful features (Price, Ratings, RAM) from the active dataset to create clusters!")
    
    active_ds = st.session_state.get('active_dataset')
    
    if not active_ds or not os.path.exists(active_ds):
        st.warning("Please select or scrape a dataset first.")
    else:
        delimiter = ';' if 'serpapi' in active_ds else ','
        df = pd.read_csv(active_ds, sep=delimiter)
        
        import analytics_3d
        df_clean, numerical_cols, log_messages = analytics_3d.extract_features(df)
        
        with st.expander("⚙️ Data Cleaning & Feature Extraction Log", expanded=False):
            st.write(f"Loaded **{len(df)} rows**")
            for msg in log_messages:
                st.write(msg)
                
        if df_clean is not None:
            st.success(f"Successfully extracted clean features! Found **{len(df_clean)}** valid products with full data.")
            
            # UI Controls for plotting
            st.markdown("### 🎛️ Configure Axes")
            col1, col2, col3 = st.columns(3)
            x_axis = col1.selectbox("X-Axis", numerical_cols, index=0)
            y_axis = col2.selectbox("Y-Axis", numerical_cols, index=1 if len(numerical_cols) > 1 else 0)
            z_axis = col3.selectbox("Z-Axis", numerical_cols, index=2 if len(numerical_cols) > 2 else 0)
            
            # --- Dr. Ata's Algorithms ---
            st.markdown("---")
            st.markdown("### 📐 DSAI 103: 3D Point Cloud Algorithms (Dr. Ata)")
            
            algo_col1, algo_col2 = st.columns(2)
            algo_type = algo_col1.selectbox("Select Application", ["None (Base Scatter)", "Highlight Longest", "Smooth Noise"])
            threshold = algo_col2.slider("Threshold (For Longest-Like or Smoothing)", min_value=0.1, max_value=2000.0, value=100.0, step=0.1)
            
            st.markdown("---")
            st.markdown("### 🎥 Interactive Camera Controls")
            st.write("Adjust the sliders below to rotate the 3D plot dynamically!")
            cam_col1, cam_col2 = st.columns(2)
            elevation = cam_col1.slider("Elevation (Vertical Angle)", min_value=-90, max_value=90, value=20)
            azimuth = cam_col2.slider("Azimuth (Horizontal Angle)", min_value=-180, max_value=180, value=30)
            
            # 1. Run the Math Algorithm
            df_plot, colors, centroid, max_dist = analytics_3d.apply_algorithm(df_clean, x_axis, y_axis, z_axis, algo_type, threshold)
            
            if algo_type == "Highlight Longest":
                st.info(f"📍 **Mathematical Centroid**: `({centroid[0]:.2f}, {centroid[1]:.2f}, {centroid[2]:.2f})`")
                st.info(f"📏 **Absolute Max Distance**: `{max_dist:.4f}`")
                st.success("Points 'Like Longest' (within threshold of max distance) are highlighted in **RED**!")
            elif algo_type == "Smooth Noise":
                st.success("Applied Vector Averaging (U) to smooth noise and pull points towards their local neighbors.")
            
            # 2. Generate and Render Plot
            fig = analytics_3d.generate_3d_plot(df_plot, x_axis, y_axis, z_axis, elevation, azimuth, colors=colors, centroid=centroid)
            st.pyplot(fig)
        else:
            st.warning("Not enough numerical columns could be extracted from this dataset to plot a 3D graph.")

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits import mplot3d

def extract_features(df):
    """
    Cleans the dataframe by extracting numerical features like Price, Rating, RAM, and Storage.
    Returns the cleaned dataframe, the list of available numerical columns, and an extraction log.
    """
    log_messages = []
    
    # Clean Price
    if 'price' in df.columns:
        df['Clean_Price'] = pd.to_numeric(df['price'].astype(str).str.replace(r'[^\d.]', '', regex=True), errors='coerce')
        log_messages.append("✅ Extracted pure numerical `Clean_Price`")
        
    # Clean Rating
    rating_col = 'rating' if 'rating' in df.columns else 'ratings' if 'ratings' in df.columns else None
    if rating_col:
        df['Clean_Rating'] = pd.to_numeric(df[rating_col].astype(str).str.replace(r'[^\d.]', '', regex=True), errors='coerce')
        log_messages.append("✅ Extracted pure numerical `Clean_Rating`")
    
    # Extract RAM and Storage for SerpApi
    if 'ram' in df.columns:
        df['RAM_GB'] = pd.to_numeric(df['ram'].astype(str).str.extract(r'(\d+)')[0], errors='coerce')
        log_messages.append("✅ Extracted `RAM_GB` from SerpApi dedicated column")
    if 'memory_storage_capacity' in df.columns:
        df['Storage_GB'] = pd.to_numeric(df['memory_storage_capacity'].astype(str).str.extract(r'(\d+)')[0], errors='coerce')
        log_messages.append("✅ Extracted `Storage_GB` from SerpApi dedicated column")
        
    # Extract RAM and Storage for Noon
    if 'specifications' in df.columns:
        df['RAM_GB'] = df['specifications'].astype(str).str.extract(r'RAM Size:\s*(\d+)')[0]
        df['RAM_GB'] = pd.to_numeric(df['RAM_GB'], errors='coerce')
        log_messages.append("✅ Extracted `RAM_GB` from Noon specifications text")
        
        df['Storage_GB'] = df['specifications'].astype(str).str.extract(r'Internal Memory:\s*(\d+)')[0]
        df['Storage_GB'] = pd.to_numeric(df['Storage_GB'], errors='coerce')
        log_messages.append("✅ Extracted `Storage_GB` from Noon specifications text")

    # Determine which numerical columns we successfully built
    numerical_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and ('Clean' in c or '_GB' in c)]
    
    if len(numerical_cols) < 3:
        return None, [], log_messages
        
    df_clean = df.dropna(subset=numerical_cols).copy()
    return df_clean, numerical_cols, log_messages

def apply_algorithm(df_clean, x_axis, y_axis, z_axis, algo_type, threshold):
    """Applies Dr. Ata's 3D Point Cloud Algorithms"""
    pts = df_clean[[x_axis, y_axis, z_axis]].values
    colors = None
    centroid = None
    max_dist = None
    
    if algo_type == "Highlight Longest":
        # 1. Centroid Calculation
        centroid = np.mean(pts, axis=0)
        
        # 2. Euclidean distance to centroid
        dists = np.linalg.norm(pts - centroid, axis=1)
        
        # 3. Max distance
        max_dist = np.max(dists)
        
        # 4. Find points 'like longest'
        diffs = np.abs(max_dist - dists)
        
        colors = ['#42d4f4'] * len(pts)  # base color
        
        # Color 'like longest' points red
        for i, diff in enumerate(diffs):
            if diff < threshold:
                colors[i] = 'red'
                
        return df_clean, colors, centroid, max_dist
        
    elif algo_type == "Smooth Noise":
        new_pts = np.copy(pts)
        
        # Smoothing Algorithm: P' = P + U
        for i, P in enumerate(pts):
            diffs_vectors = pts - P
            dists = np.linalg.norm(diffs_vectors, axis=1)
            
            # Neighbors within threshold distance (excluding itself where dist=0)
            neighbors = diffs_vectors[(dists < threshold) & (dists > 0)]
            
            if len(neighbors) > 0:
                U = np.mean(neighbors, axis=0)
                new_pts[i] = P + U
                
        # Return smoothed dataframe
        df_smooth = df_clean.copy()
        df_smooth[x_axis] = new_pts[:, 0]
        df_smooth[y_axis] = new_pts[:, 1]
        df_smooth[z_axis] = new_pts[:, 2]
        
        return df_smooth, None, None, None

    # Base Scatter
    return df_clean, None, None, None

def generate_3d_plot(df_clean, x_axis, y_axis, z_axis, elevation, azimuth, colors=None, centroid=None):
    """
    Generates the Matplotlib 3D Scatter plot figure based on user camera inputs.
    """
    fig = plt.figure(figsize=(12, 8), facecolor='#0e1117') 
    ax = fig.add_subplot(111, projection='3d')
    ax.set_facecolor('#0e1117')
    
    # Customizing axes colors for dark mode integration
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.xaxis.pane.set_edgecolor('#444444')
    ax.yaxis.pane.set_edgecolor('#444444')
    ax.zaxis.pane.set_edgecolor('#444444')
    
    ax.xaxis.label.set_color('white')
    ax.yaxis.label.set_color('white')
    ax.zaxis.label.set_color('white')
    ax.tick_params(colors='lightgrey')
    
    if colors is None:
        # Default 3D Scatter Plot with a color gradient based on the Z-axis
        scatter = ax.scatter(
            df_clean[x_axis], 
            df_clean[y_axis], 
            df_clean[z_axis], 
            c=df_clean[z_axis],
            cmap='plasma', 
            s=80, 
            alpha=0.8, 
            edgecolors='w',
            linewidth=0.5
        )
        # Add colorbar
        cbar = fig.colorbar(scatter, ax=ax, shrink=0.5, pad=0.1)
        cbar.ax.yaxis.set_tick_params(color='white')
        plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color='white')
        cbar.set_label(z_axis, color='white')
    else:
        # Algorithm applied custom colors (like highlighting red)
        ax.scatter(
            df_clean[x_axis], 
            df_clean[y_axis], 
            df_clean[z_axis], 
            c=colors, 
            s=80, 
            alpha=0.8, 
            edgecolors='w',
            linewidth=0.5
        )
        
    if centroid is not None:
        # Plot the Centroid as a big yellow star
        ax.scatter([centroid[0]], [centroid[1]], [centroid[2]], c='yellow', s=300, marker='*', edgecolors='black', label='Centroid')
        ax.legend(facecolor='#0e1117', labelcolor='white')
    
    # Apply Camera Angle
    ax.view_init(elev=elevation, azim=azimuth)
    
    # Labels
    ax.set_xlabel(x_axis, labelpad=15)
    ax.set_ylabel(y_axis, labelpad=15)
    ax.set_zlabel(z_axis, labelpad=15)
    ax.set_title(f"3D Analysis: {x_axis} vs {y_axis} vs {z_axis}", color='white', pad=30, size=16, weight='bold')
    
    return fig

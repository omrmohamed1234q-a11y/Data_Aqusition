import networkx as nx
from pyvis.network import Network
from networkx.algorithms import community
import pandas as pd

def build_and_analyze_network(df, rel_type):
    """
    Builds a NetworkX graph from a DataFrame, runs centrality and community detection
    algorithms, and generates a Pyvis visualization.
    """
    G = nx.Graph()
    edges = []
    
    # Identify title column
    title_col = 'title' if 'title' in df.columns else 'name' if 'name' in df.columns else None
    if not title_col:
        raise ValueError("Dataset missing the required 'title' or 'name' column.")
        
    for _, row in df.iterrows():
        main_title = str(row[title_col])
        if pd.isna(main_title) or main_title == 'nan': continue
        
        # Shorten titles for cleaner visuals
        main_words = main_title.split()
        main_short = " ".join(main_words[:4]) if len(main_words) >= 4 else main_title
        
        # 1. By Recommendations
        if rel_type.startswith("1"):
            rec_col = 'recommendations' if 'recommendations' in df.columns else 'related_items' if 'related_items' in df.columns else None
            if not rec_col: continue
            
            recs_raw = str(row[rec_col])
            if pd.isna(recs_raw) or recs_raw == 'nan' or recs_raw == 'No recommendations': continue
            
            # Beginner-friendly way to clean the string without 'ast'
            clean_str = recs_raw.replace("[", "").replace("]", "").replace("'", "").replace('"', "")
            recs_list = clean_str.split(",")
                
            for rec in recs_list:
                rec_str = str(rec).strip()
                if rec_str and rec_str != 'No recommendations':
                    rec_words = rec_str.split()
                    rec_short = " ".join(rec_words[:4]) if len(rec_words) >= 4 else rec_str
                    edges.append((main_short, rec_short))
                    
        # 2. By Price Ranges
        elif rel_type.startswith("2"):
            if 'price' in df.columns:
                price_str = str(row['price'])
                # Beginner-friendly way to keep only numbers without 're'
                price_clean = ""
                for char in price_str:
                    if char.isdigit() or char == '.':
                        price_clean += char
                        
                if price_clean:
                    try:
                        price = float(price_clean)
                        if price < 10000: tier = "💰 Budget (< 10k EGP)"
                        elif 10000 <= price < 20000: tier = "💵 Mid-Range (10k-20k EGP)"
                        elif 20000 <= price < 40000: tier = "💎 High-End (20k-40k EGP)"
                        else: tier = "👑 Flagship (40k+ EGP)"
                        edges.append((main_short, tier))
                    except: pass
                    
        # 3. By Ratings
        elif rel_type.startswith("3"):
            rating_col = 'rating' if 'rating' in df.columns else 'ratings' if 'ratings' in df.columns else None
            if rating_col:
                rating_str = str(row[rating_col])
                # Beginner-friendly way to keep only numbers without 're'
                rating_clean = ""
                for char in rating_str:
                    if char.isdigit() or char == '.':
                        rating_clean += char
                        
                if rating_clean:
                    try:
                        rating = float(rating_clean)
                        if rating >= 4.5: tier = "⭐⭐⭐⭐⭐ Top Rated (4.5 - 5.0)"
                        elif rating >= 4.0: tier = "⭐⭐⭐⭐ Great (4.0 - 4.4)"
                        elif rating >= 3.0: tier = "⭐⭐⭐ Average (3.0 - 3.9)"
                        else: tier = "⭐ Poor (< 3.0)"
                        edges.append((main_short, tier))
                    except: pass
                    
    # Build Graph
    G.add_edges_from(set(edges))
    
    if len(G.nodes) == 0:
        return None, None, None, None
        
    # --- GRAPH THEORY ANALYTICS ---
    density = nx.density(G)
    deg_centrality = nx.degree_centrality(G)
    bet_centrality = nx.betweenness_centrality(G)
    communities = list(community.greedy_modularity_communities(G))
    num_communities = len(communities)
    max_degree = max(dict(G.degree()).values()) if G.degree() else 0
    
    metrics = {
        "density": density,
        "num_communities": num_communities,
        "max_degree": max_degree,
        "nodes": len(G.nodes),
        "edges": len(G.edges)
    }
    
    top_deg = sorted(deg_centrality.items(), key=lambda x: x[1], reverse=True)[:5]
    top_bet = sorted(bet_centrality.items(), key=lambda x: x[1], reverse=True)[:5]
    
    # --- PYVIS VISUALIZATION ---
    colors = ['#e6194B', '#3cb44b', '#ffe119', '#4363d8', '#f58231', '#911eb4', '#42d4f4', '#f032e6', '#bfef45', '#fabed4', '#469990']
    community_colors = {}
    for i, comm in enumerate(communities):
        color = colors[i % len(colors)]
        for node in comm:
            community_colors[node] = color
            
    max_deg_val = max(deg_centrality.values()) if deg_centrality else 1
    for node in G.nodes():
        # Mathematical Scaling
        size = (deg_centrality[node] / max_deg_val) * 40 + 10 if max_deg_val > 0 else 15
        G.nodes[node]['size'] = size
        G.nodes[node]['color'] = community_colors.get(node, '#ffffff')
        G.nodes[node]['title'] = f"Node: {node}\nDegree Cent: {deg_centrality[node]:.3f}\nBetweenness Cent: {bet_centrality[node]:.3f}"
        
    net = Network(height="650px", width="100%", bgcolor="#0e1117", font_color="white")
    if rel_type.startswith("1"):
        net.barnes_hut(gravity=-8000, spring_length=200, spring_strength=0.01)
    else:
        net.repulsion(node_distance=150, central_gravity=0.15, spring_length=150)
        
    net.from_nx(G)
    
    return net, metrics, top_deg, top_bet

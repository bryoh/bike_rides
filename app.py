import streamlit as st
import pandas as pd
import sqlite3
import numpy as np
import polyline
import plotly.express as px  # type: ignore
import plotly.graph_objects as go  # type: ignore
import os
from typing import Any
from physics import PhysicsEngine, FatigueModel

st.set_page_config(page_title="Cycling Performance Dashboard", layout="wide")

DB_PATH = os.getenv("CYCLING_DB_PATH", "cycling_data.db")

# --- Database Connection ---
def load_data():
    conn = sqlite3.connect(DB_PATH)
    df_activities = pd.read_sql_query("SELECT * FROM activities", conn)
    df_segments = pd.read_sql_query("SELECT * FROM segments", conn)
    df_efforts = pd.read_sql_query("SELECT * FROM segment_efforts", conn)
    conn.close()
    return df_activities, df_segments, df_efforts

# --- Calculations ---
def process_fatigue(df_activities, rest_hr, max_hr_input):
    fm = FatigueModel()
    # Ensure naive Timestamps for all operations
    df_activities['start_date'] = pd.to_datetime(df_activities['start_date']).dt.tz_localize(None)
    
    # --- HR Imputation ---
    # 1. Fill 0/NaN with median for that activity type
    # 2. If no heartrate exists at all, fallback to a moderate effort (e.g. 140bpm)
    df_activities['average_heartrate'] = df_activities['average_heartrate'].replace(0, np.nan)
    
    type_medians = df_activities.groupby('type')['average_heartrate'].transform('median')
    df_activities['average_heartrate'] = df_activities['average_heartrate'].fillna(type_medians)
    df_activities['average_heartrate'] = df_activities['average_heartrate'].fillna(140.0) # Global fallback
    
    df_activities = df_activities.sort_values('start_date')
    
    # Create daily series
    start_date = df_activities['start_date'].min().normalize()
    end_date = pd.Timestamp.now().normalize()
    date_range = pd.date_range(start=start_date, end=end_date)
    daily_trimp = pd.Series(0.0, index=date_range)
    daily_dist = pd.Series(0.0, index=date_range)
    
    for _, row in df_activities.iterrows():
        trimp = fm.calculate_trimp(row['moving_time'], row['average_heartrate'], max_hr_input, rest_hr)
        # Normalize to midnight to match index
        activity_date = row['start_date'].normalize()
        if activity_date in daily_trimp.index:
            daily_trimp[activity_date] += trimp
            daily_dist[activity_date] += row['distance'] / 1000.0 # Convert to km
        
    ctl, atl, tsb = fm.calculate_metrics(daily_trimp.values)
    
    df_metrics = pd.DataFrame({
        'Date': date_range,
        'TRIMP': daily_trimp.values,
        'Distance': daily_dist.values,
        'Fitness (CTL)': ctl,
        'Fatigue (ATL)': atl,
        'Form (TSB)': tsb
    })
    return df_metrics

# --- Sidebar ---
st.sidebar.header("Biological Markers")
rest_hr = st.sidebar.number_input("Resting Heart Rate", value=60)
max_hr_input = st.sidebar.number_input("Max Heart Rate", value=190)

st.sidebar.markdown("---")
st.sidebar.header("Sync Status")
try:
    conn = sqlite3.connect(DB_PATH)
    total_act = int(pd.read_sql_query("SELECT COUNT(*) FROM activities", conn).iloc[0, 0])  # type: ignore
    synced_act = int(pd.read_sql_query("SELECT COUNT(DISTINCT activity_id) FROM segment_efforts", conn).iloc[0, 0])  # type: ignore
    conn.close()
    
    st.sidebar.write(f"Activities: {total_act}")
    st.sidebar.write(f"Synced (Segment Efforts): {synced_act}")
    
    progress = float(synced_act) / float(total_act) if total_act > 0 else 0.0
    st.sidebar.progress(progress)
    
    if st.sidebar.button("Fetch More Data (Next Batch)"):
        with st.spinner("Syncing next batch from Strava..."):
            import subprocess
            subprocess.run(["python3", "sync.py"])
            subprocess.run(["python3", "weather.py"])
            st.rerun()

except Exception as e:
    st.sidebar.error(f"Sync Stats Error: {e}")

st.sidebar.markdown("---")
st.sidebar.header("Route Analysis")
match_threshold = st.sidebar.slider("Route Match Threshold (%)", 5, 100, 15) / 100.0

st.sidebar.markdown("---")
st.sidebar.header("Equipment & Physics")
total_weight = st.sidebar.slider("Total System Weight (kg)", 70.0, 150.0, 102.0)
cda_val = st.sidebar.slider("CdA (Aero Drag Area)", 0.20, 0.60, 0.35)
crr_val = st.sidebar.slider("Crr (Rolling Resistance)", 0.002, 0.010, 0.005, step=0.001)

# --- Main App ---
st.title("🚴‍♂️ Cycling Performance & Wind-Impact Dashboard")

try:
    df_activities, df_segments, df_efforts = load_data()
    
    if df_activities.empty:
        st.warning("No activities found in the database. Please run the sync script first.")
    else:
        tab1, tab2, tab3, tab4 = st.tabs(["📈 Training Load", "⛰️ Climb Analysis", "📋 Activity Log", "🔄 Matched Rides"])
        
        with tab1:
            st.subheader("Training Stress Balance (CTL/ATL/TSB)")
            df_metrics = process_fatigue(df_activities, rest_hr, max_hr_input)
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=df_metrics['Date'], y=df_metrics['Fitness (CTL)'], name='Fitness (CTL)', line=dict(color='green')))
            fig.add_trace(go.Scatter(x=df_metrics['Date'], y=df_metrics['Fatigue (ATL)'], name='Fatigue (ATL)', line=dict(color='red')))
            fig.add_trace(go.Scatter(x=df_metrics['Date'], y=df_metrics['Form (TSB)'], name='Form (TSB)', fill='tozeroy', line=dict(color='blue')))
            
            fig.update_layout(xaxis_title="Date", yaxis_title="Stress Score", height=500, title="Fitness Trend (CTL/ATL/TSB)")
            st.plotly_chart(fig, use_container_width=True)
            
            # Weekly Load Chart
            st.subheader("Weekly Training Impulse (TRIMP)")
            df_weekly = df_metrics.set_index('Date').resample('W').sum().reset_index()
            fig_bar = px.bar(df_weekly, x='Date', y='TRIMP', 
                            title="Weekly Training Load",
                            color_discrete_sequence=['orange'])
            st.plotly_chart(fig_bar, use_container_width=True)
            
            # Form explanation
            current_tsb = df_metrics['Form (TSB)'].iloc[-1]
            st.metric("Current Form (TSB)", f"{current_tsb:.1f}")
            
            # Year-over-Year Progression
            st.markdown("---")
            st.subheader("📅 Year-over-Year Fitness Comparison")
            
            # Prepare YoY data
            df_yoy = df_metrics.copy()
            df_yoy['Year'] = df_yoy['Date'].dt.year
            df_yoy['DayOfYear'] = df_yoy['Date'].dt.dayofyear
            
            fig_yoy = go.Figure()
            colors = {2024: 'lightgray', 2025: 'lightblue', 2026: 'orange'}
            
            for year in sorted(df_yoy['Year'].unique()):
                df_year = df_yoy[df_yoy['Year'] == year]
                fig_yoy.add_trace(go.Scatter(
                    x=df_year['DayOfYear'], 
                    y=df_year['Fitness (CTL)'],
                    name=str(year),
                    line=dict(color=colors.get(year, None), width=3 if year == 2026 else 2),
                    hovertemplate=f"Year: {year}<br>Day: %{{x}}<br>CTL: %{{y:.1f}}"
                ))
            
            fig_yoy.update_layout(
                xaxis_title="Day of Year",
                yaxis_title="Fitness (CTL)",
                title="Fitness Level by Season",
                height=400,
                hovermode='x unified'
            )
            st.plotly_chart(fig_yoy, use_container_width=True)
            
            # Cumulative Mileage Chart
            st.subheader("🚴‍♂️ Year-over-Year Cumulative Distance")
            df_yoy['CumDist'] = df_yoy.groupby('Year')['Distance'].cumsum()
            
            fig_dist = go.Figure()
            for year in sorted(df_yoy['Year'].unique()):
                df_year = df_yoy[df_yoy['Year'] == year]
                fig_dist.add_trace(go.Scatter(
                    x=df_year['DayOfYear'], 
                    y=df_year['CumDist'],
                    name=str(year),
                    line=dict(color=colors.get(year, None), width=3 if year == 2026 else 2),
                    hovertemplate=f"Year: {year}<br>Day: %{{x}}<br>Total: %{{y:.1f}} km"
                ))
            
            fig_dist.update_layout(
                xaxis_title="Day of Year",
                yaxis_title="Cumulative Distance (km)",
                title="Mileage by Season",
                height=400,
                hovermode='x unified'
            )
            st.plotly_chart(fig_dist, use_container_width=True)
            
            st.info("💡 **Tip:** These charts overlay your training load and mileage by day-of-year to show if you are ahead or behind your progress from previous years.")

            if current_tsb < -20:
                st.error("Overload: You are significantly fatigued. High injury risk.")
            elif -20 <= current_tsb < -5:
                st.warning("Productive: You are building fitness.")
            elif -5 <= current_tsb < 5:
                st.info("Fresh: Ready for a race or hard effort.")
            else:
                st.success("Transition: Detraining or full recovery.")

        with tab2:
            st.subheader("Favorite Segment Deep-Dive")
            
            # Identify top segments by frequency
            top_segments = df_efforts['segment_id'].value_counts().head(10).index
            segment_names = df_segments[df_segments['segment_id'].isin(top_segments)]['name'].unique()
            
            selected_seg_name = st.selectbox("Select a Favorite Climb", segment_names)
            selected_seg_id = df_segments[df_segments['name'] == selected_seg_name]['segment_id'].values[0]
            
            seg_efforts = df_efforts[df_efforts['segment_id'] == selected_seg_id].copy()
            seg_efforts['start_date'] = pd.to_datetime(seg_efforts['start_date']).dt.tz_localize(None)
            
            # Physics Calculation
            pe = PhysicsEngine()
            
            # Get segment details
            seg_data = df_segments[df_segments['segment_id'] == selected_seg_id].iloc[0]
            seg_dist = seg_data['distance']
            seg_grade = seg_data['average_grade']
            
            # Fetch start/end latlng for bearing
            activity_ids = seg_efforts['activity_id'].unique()
            activities_coord = df_activities[df_activities['activity_id'].isin(activity_ids)][['activity_id', 'start_latlng', 'end_latlng']]
            
            powers = []
            for _, effort in seg_efforts.iterrows():
                # Estimate bearing from activity start/end
                act_row = activities_coord[activities_coord['activity_id'] == effort['activity_id']].iloc[0]
                try:
                    slat, slon = eval(act_row['start_latlng'].replace("root=", ""))
                    elat, elon = eval(act_row['end_latlng'].replace("root=", ""))
                    bearing = pe.calculate_bearing(slat, slon, elat, elon)
                except Exception:
                    bearing = 0.0
                
                speed_ms = seg_dist / effort['moving_time']
                
                p = pe.calculate_virtual_power(
                    speed_ms = speed_ms,
                    grade_pct = seg_grade,
                    total_weight_kg = total_weight,
                    cda = cda_val,
                    crr = crr_val,

                    wind_speed_ms = effort['wind_speed'] if not pd.isna(effort['wind_speed']) else 0.0,
                    wind_direction_deg = effort['wind_direction'] if not pd.isna(effort['wind_direction']) else 0.0,
                    segment_bearing_deg = bearing
                )
                powers.append(p)
            
            seg_efforts['estimated_power'] = powers
            seg_efforts['speed_kmh'] = (seg_dist / seg_efforts['moving_time']) * 3.6
            # Use elevation_high - elevation_low since segments table doesn't have total_elevation_gain
            elev_diff = seg_data['elevation_high'] - seg_data['elevation_low']
            seg_efforts['vam'] = (elev_diff / (seg_efforts['moving_time'] / 3600.0))
            
            # Clean HR for Plotly 'size' (must be > 0 and non-NaN)
            seg_efforts['viz_hr'] = seg_efforts['average_heartrate'].fillna(seg_efforts['average_heartrate'].median())
            seg_efforts['viz_hr'] = seg_efforts['viz_hr'].fillna(140).replace(0, 140)
            
            # Calculate Relative Wind (Tailwind Component)
            # wind_direction is "from" angle. 
            # Tailwind = -V_wind * cos(bearing - wind_from)
            import numpy as np
            rel_winds = []
            for _, row in seg_efforts.iterrows():
                if row['wind_speed'] is not None and row['wind_direction'] is not None:
                    # Convert to radians
                    b_rad = np.radians(bearing)
                    w_rad = np.radians(row['wind_direction'])
                    tw = -row['wind_speed'] * np.cos(b_rad - w_rad)
                    rel_winds.append(tw)
                else:
                    rel_winds.append(0)
            seg_efforts['relative_wind'] = rel_winds
            seg_efforts['w_kg'] = seg_efforts['estimated_power'] / total_weight

            st.subheader("The Excuse Meter: Speed vs. Wind")
            fig_wind = px.scatter(seg_efforts, x='relative_wind', y='speed_kmh',
                                  color='estimated_power', size='viz_hr',
                                  hover_data=['start_date', 'wind_speed', 'wind_direction'],
                                  trendline="ols",
                                  title="How much did the wind help/hurt?",
                                  labels={'relative_wind': 'Tailwind Component (m/s)', 'speed_kmh': 'Speed (km/h)'})
            st.plotly_chart(fig_wind, use_container_width=True)
            
            st.info("💡 **How to read this:** Points to the right had a tailwind; points to the left had a headwind. The trendline shows your 'base' speed at 0 wind.")

            # Power Trend with Selection
            fig_p = px.scatter(seg_efforts, x='start_date', y='estimated_power',
                               size='viz_hr', color='estimated_power',
                               hover_data=['average_heartrate', 'speed_kmh', 'wind_speed', 'wind_direction'],
                               title=f"Virtual Power Trends on {selected_seg_name}",
                               labels={'estimated_power': 'Virtual Power (W)', 'start_date': 'Date', 'viz_hr': 'HR (Size)'})
            
            st.write("Click a point on the chart below to see the route trace on the map.")
            event_seg: Any = st.plotly_chart(fig_p, use_container_width=True, on_select="rerun", key="segment_plot")

            selected_effort_poly = None
            if event_seg.selection and event_seg.selection['points']:
                pt_idx = event_seg.selection['points'][0]['point_index']
                # Map back to the dataframe (assuming fig_p uses seg_efforts directly)
                # Note: Plotly might reorder if there's sorting, but here it's chronological.
                # To be safe, we can use custom_data if needed, but let's try direct index first.
                try:
                    selected_effort = seg_efforts.iloc[pt_idx]
                    # We need the map_polyline from activities for this effort
                    act_id = selected_effort['activity_id']
                    act_row = df_activities[df_activities['activity_id'] == act_id].iloc[0]
                    selected_effort_poly = act_row['map_polyline']
                except Exception:
                    pass

            # Segment Map
            import folium
            from streamlit_folium import st_folium  # type: ignore[import-untyped]
            
            # 1. Try selected effort from chart
            # 2. Fallback to most recent effort in this segment group
            # 3. Fallback to segment's own polyline
            display_poly = selected_effort_poly
            if not display_poly:
                # Get the polyline for the most recent effort in this segment
                recent_act_id = seg_efforts.sort_values('start_date', ascending=False).iloc[0]['activity_id']
                display_poly = df_activities[df_activities['activity_id'] == recent_act_id].iloc[0].get('map_polyline')
            
            if not display_poly:
                display_poly = seg_data.get('map_polyline')
            
            st.write(f"**Map View:** {'Showing selected effort' if selected_effort_poly else 'Showing most recent effort trace'}")
            if display_poly:
                pts = polyline.decode(display_poly)
                step = max(1, len(pts) // 100)
                display_pts = pts[::step]
                
                if display_pts:
                    m = folium.Map()
                    folium.PolyLine(display_pts, color="red" if selected_effort_poly else "blue", weight=5, opacity=0.8).add_to(m)
                    sw = [min(p[0] for p in display_pts), min(p[1] for p in display_pts)]
                    ne = [max(p[0] for p in display_pts), max(p[1] for p in display_pts)]
                    m.fit_bounds([sw, ne])
                    st_folium(m, use_container_width=True, height=300, returned_objects=[], key="segment_map")
            else:
                st.warning("No GPS trace available for this segment.")
            
            # VAM Trend
            fig_vam = px.scatter(seg_efforts, x='start_date', y='vam',
                                 size='viz_hr', color='estimated_power',
                                 hover_data=['average_heartrate', 'speed_kmh', 'estimated_power'],
                                 title=f"VAM (Vertical Ascent Meters/hour) on {selected_seg_name}",
                                 labels={'vam': 'VAM (m/h)', 'start_date': 'Date', 'viz_hr': 'HR (Size)'})
            st.plotly_chart(fig_vam, use_container_width=True)

            # Speed Trend
            fig_seg = px.scatter(seg_efforts, x='start_date', y='speed_kmh', 
                                 size='viz_hr', color='average_heartrate',
                                 hover_data=['average_heartrate', 'moving_time', 'vam'],
                                 title=f"Speed Trends on {selected_seg_name}",
                                 labels={'speed_kmh': 'Speed (km/h)', 'start_date': 'Date', 'viz_hr': 'HR (Size)'})
            st.plotly_chart(fig_seg, use_container_width=True)
            
            st.write(f"**Total Attempts:** {len(seg_efforts)}")
            st.write(f"**Average Speed:** {seg_efforts['speed_kmh'].mean():.2f} km/h")
            st.write(f"**Average VAM:** {seg_efforts['vam'].mean():.1f} m/h")

            st.markdown("---")
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("⏱️ Fastest Attempts (PRs)")
                st.dataframe(seg_efforts.nsmallest(5, 'moving_time')[['start_date', 'moving_time', 'speed_kmh', 'vam', 'estimated_power']], 
                             hide_index=True, use_container_width=True)
            with col2:
                st.subheader("⚡ Highest Power (W/kg)")
                st.dataframe(seg_efforts.nlargest(5, 'w_kg')[['start_date', 'w_kg', 'estimated_power', 'vam', 'speed_kmh']], 
                             hide_index=True, use_container_width=True)

            # Cross-Segment W/kg Analysis
            st.markdown("---")
            st.subheader("📊 Performance Across All Segments")

            # Aggregate all efforts for a broad overview
            all_efforts = df_efforts.copy()
            # Calculate power for all efforts using current settings
            all_powers = []
            all_wkg = []
            for _, effort in all_efforts.iterrows():
                # We need segment info for each effort to get grade
                seg_info = df_segments[df_segments['segment_id'] == effort['segment_id']].iloc[0]
                seg_grade = seg_info['average_grade'] if not pd.isna(seg_info['average_grade']) else 0.0

                speed_ms = (seg_info['distance'] / effort['moving_time'])

                p = pe.calculate_virtual_power(
                    speed_ms = speed_ms,
                    grade_pct = seg_grade,
                    total_weight_kg = total_weight,
                    cda = cda_val,
                    crr = crr_val,

                    wind_speed_ms = effort['wind_speed'] if not pd.isna(effort['wind_speed']) else 0.0,
                    wind_direction_deg = effort['wind_direction'] if not pd.isna(effort['wind_direction']) else 0.0,
                    segment_bearing_deg = 0 # Default for broad analysis
                )
                all_powers.append(p)
                all_wkg.append(p / total_weight)

            all_efforts['estimated_power'] = all_powers
            all_efforts['w_kg'] = all_wkg
            # Link back to segment names and grades
            all_efforts = all_efforts.merge(df_segments[['segment_id', 'name', 'average_grade', 'distance']], on='segment_id')
            all_efforts['grade_pct'] = all_efforts['average_grade']

            fig_all = px.scatter(all_efforts, x='grade_pct', y='w_kg',
                                 color='name', size='moving_time',
                                 hover_data=['name', 'start_date', 'estimated_power'],
                                 custom_data=['segment_id'],
                                 title="Watts/kg vs. Gradient (All Segments)",
                                 labels={'grade_pct': 'Gradient (%)', 'w_kg': 'Watts/kg'})

            st.write("Click a point on the chart below to zoom in on that specific segment's GPS trace.")
            event_all: Any = st.plotly_chart(fig_all, use_container_width=True, on_select="rerun", key="all_segments_plot")

            selected_all_seg_id = None
            if event_all.selection and event_all.selection.get('points'):
                pt = event_all.selection['points'][0]
                # Try both common naming conventions for custom data
                cdata = pt.get('custom_data') or pt.get('customdata')
                if cdata and len(cdata) > 0:
                    selected_all_seg_id = cdata[0]
                else:
                    # Fallback to point_index if custom data is missing
                    # Note: May be inaccurate with multiple color traces, but prevents crash
                    idx = pt.get('point_index')
                    if idx is not None and idx < len(all_efforts):
                        selected_all_seg_id = all_efforts.iloc[idx]['segment_id']

            # Map for All Segments Analysis
            if selected_all_seg_id:
                seg_info = df_segments[df_segments['segment_id'] == selected_all_seg_id].iloc[0]
                display_poly = seg_info.get('map_polyline')
                
                # If segment itself has no polyline, try the most recent effort trace
                if not display_poly:
                    recent_effort = df_efforts[df_efforts['segment_id'] == selected_all_seg_id].sort_values('start_date', ascending=False).iloc[0]
                    act_row = df_activities[df_activities['activity_id'] == recent_effort['activity_id']].iloc[0]
                    display_poly = act_row.get('map_polyline')

                if display_poly:
                    st.write(f"**Segment Map:** {seg_info['name']}")
                    pts = polyline.decode(display_poly)
                    step = max(1, len(pts) // 100)
                    display_pts = pts[::step]
                    
                    if display_pts:
                        m_all = folium.Map()
                        folium.PolyLine(display_pts, color="orange", weight=5, opacity=0.8).add_to(m_all)
                        sw = [min(p[0] for p in display_pts), min(p[1] for p in display_pts)]
                        ne = [max(p[0] for p in display_pts), max(p[1] for p in display_pts)]
                        m_all.fit_bounds([sw, ne])
                        st_folium(m_all, use_container_width=True, height=300, returned_objects=[], key="all_segments_map")
                else:
                    st.warning("No GPS trace available for this segment.")

            st.info("💡 **How to read this:** This shows your intensity across different climbs. Steeper climbs usually require higher W/kg to maintain speed.")


        with tab4:
            st.subheader("🔄 Matched Rides (Route Similarity)")
            st.write(f"Comparing activities that share >{match_threshold*100:.0f}% of the same route.")
            
            # Extract polylines and group by similarity
            df_routes = df_activities[df_activities['map_polyline'].notna()].copy()
            if df_routes.empty:
                st.info("No route data found. Click 'Fetch More Data' to sync polylines from Strava.")
            else:
                # Cache for decoded points to speed up comparison
                if 'route_cache' not in st.session_state:
                    st.session_state.route_cache = {}
                
                def get_route_points(poly):
                    if poly not in st.session_state.route_cache:
                        points = polyline.decode(poly)
                        # Round to reduce precision slightly for better matching
                        st.session_state.route_cache[poly] = set([(round(p[0], 4), round(p[1], 4)) for p in points])
                    return st.session_state.route_cache[poly]

                # Simple Jaccard Similarity on coordinate sets
                matched_groups = []
                processed_ids = set()
                
                activities_list = df_routes.to_dict('records')
                
                for i, act1 in enumerate(activities_list):
                    if act1['activity_id'] in processed_ids:
                        continue
                    
                    current_group = [act1]
                    processed_ids.add(act1['activity_id'])
                    set1 = get_route_points(act1['map_polyline'])
                    
                    if not set1:
                        continue

                    for j, act2 in enumerate(activities_list[i+1:]):
                        if act2['activity_id'] in processed_ids:
                            continue
                        
                        set2 = get_route_points(act2['map_polyline'])
                        if not set2:
                            continue
                        
                        # Distance check: Must be within 10% of the same length to be a "matched" ride
                        dist_diff = abs(act1['distance'] - act2['distance']) / act1['distance']
                        
                        intersection = len(set1.intersection(set2))
                        union = len(set1.union(set2))
                        similarity = intersection / union if union > 0 else 0
                        
                        if similarity >= match_threshold and dist_diff <= 0.10: 
                            current_group.append(act2)
                            processed_ids.add(act2['activity_id'])
                    
                    if len(current_group) > 1:
                        matched_groups.append(current_group)

                if not matched_groups:
                    st.write(f"No matched routes found yet (analyzed {len(df_routes)} activities).")
                    st.info("💡 **Note:** Rides must share ~{match_threshold*100:.0f}% of the same GPS coordinates to be matched. If you often start/end at different spots, they may not meet this threshold.")
                else:
                    # Sort groups by total elevation gain of the first ride in each group, descending
                    matched_groups.sort(key=lambda g: g[0]['total_elevation_gain'], reverse=True)
                    
                    for group in matched_groups:
                        group_name = group[0]['name']
                        group_dist_km = group[0]['distance'] / 1000.0
                        group_elev = group[0]['total_elevation_gain']
                        with st.expander(f"📍 {group_name} ({group_dist_km:.1f} km, {group_elev:.0f}m gain, {len(group)} rides)"):
                            df_group = pd.DataFrame(group)
                            df_group['start_date_str'] = pd.to_datetime(df_group['start_date']).dt.strftime('%Y-%m-%d')
                            
                            # Calculate speeds
                            df_group['kph'] = (df_group['distance'] / 1000.0) / (df_group['moving_time'] / 3600.0)
                            df_group['mph'] = df_group['kph'] * 0.621371
                            df_group['moving_time_min'] = df_group['moving_time'] / 60.0
                            
                            # Efficiency Factor (EF) = Power / HR
                            def calc_ef(row):
                                # Use .get() to avoid KeyError if Strava hasn't provided this column in the current sync
                                p = row.get('average_watts') if not pd.isna(row.get('average_watts')) and row.get('average_watts', 0) > 0 else None
                                if p is None:
                                    v = (row['distance'] / row['moving_time'])
                                    grade = (row['total_elevation_gain'] / row['distance']) if row['distance'] > 0 else 0
                                    p = pe.calculate_virtual_power(v, grade*100, total_weight, cda_val, crr_val)
                                hr = row['average_heartrate']
                                return p / hr if not pd.isna(hr) and hr > 0 else None
                            
                            df_group['EF'] = df_group.apply(calc_ef, axis=1)

                            # Selection handling
                            selection_key = f"selection_{group[0]['activity_id']}"
                            selected_poly = df_group.iloc[0]['map_polyline'] # Default
                            
                            st.write("Click a row below to show that specific ride's GPS trace on the map.")
                            
                            event: Any = st.dataframe(
                                df_group[['start_date_str', 'name', 'moving_time_min', 'kph', 'EF', 'average_heartrate', 'total_elevation_gain']].sort_values('start_date_str', ascending=False),
                                hide_index=True, 
                                use_container_width=True,
                                on_select="rerun",
                                selection_mode="single-row",
                                key=selection_key
                            )
                            
                            # Update map based on selection
                            if event.selection and event.selection['rows']:
                                selected_idx = event.selection['rows'][0]
                                # Map back to the sorted dataframe to find the right polyline
                                sorted_df = df_group.sort_values('start_date_str', ascending=False)
                                selected_poly = sorted_df.iloc[selected_idx]['map_polyline']

                            # Map Visualization
                            import folium
                            from streamlit_folium import st_folium  # type: ignore[import-untyped]
                            
                            pts = polyline.decode(selected_poly)
                            step = max(1, len(pts) // 100)
                            display_pts = pts[::step]
                            
                            if display_pts:
                                m = folium.Map()
                                folium.PolyLine(display_pts, color="red" if event.selection['rows'] else "blue", weight=5, opacity=0.8).add_to(m)
                                sw = [min(p[0] for p in display_pts), min(p[1] for p in display_pts)]
                                ne = [max(p[0] for p in display_pts), max(p[1] for p in display_pts)]
                                m.fit_bounds([sw, ne])
                                st_folium(m, use_container_width=True, height=300, returned_objects=[], key=f"map_{selection_key}")

                            col1, col2 = st.columns(2)
                            with col1:
                                fig_match = px.line(df_group.sort_values('start_date_str'), x='start_date_str', y='moving_time_min',
                                                   markers=True, title="Duration Trend")
                                fig_match.update_layout(yaxis_title="Time (min)")
                                st.plotly_chart(fig_match, use_container_width=True)
                            with col2:
                                fig_ef = px.line(df_group.sort_values('start_date_str'), x='start_date_str', y='EF',
                                                markers=True, title="Aerobic Efficiency (EF) Trend")
                                fig_ef.update_layout(yaxis_title="EF (Watts/HR)")
                                st.plotly_chart(fig_ef, use_container_width=True)

        with tab3:
            st.subheader("📋 Activity Log (Recent Rides)")
            st.dataframe(df_activities[['start_date', 'name', 'distance', 'total_elevation_gain', 'average_heartrate']].sort_values('start_date', ascending=False), 
                         use_container_width=True)

except Exception as e:
    st.error(f"Error loading dashboard: {e}")
    st.info("Ensure the database is initialized and contains data.")

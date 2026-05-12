"""
AI Sales Assistant Dashboard.
Provides interactive data visualization and analysis using Streamlit and Plotly.
"""

import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit import runtime
from streamlit.web import cli as stcli

# ==========================================
# 1. DATA ENGINE & COLOR CONFIG
# ==========================================
COLOR_MAP = {
    'Crossword': '#00e5ff', 'Bingo': '#df20df', 'Spin the Wheel': '#f1c40f',
    'Race 6': '#10d25f', 'Spin Roulette': '#38b284', 'Crossword Paradise': '#f06277',
    'Terdrup': '#8b5cf6', 'Pick 3': '#3b82f6', 'Lotto': '#a855f7',
    'Pick 4': '#f97316', 'Free Roll': '#0ea5e9'
}

@st.cache_data
def load_data():
    """
    Load and preprocess the online sales data from CSV.
    
    Returns:
        tuple: A cleaned Pandas DataFrame and a list of product column names.
    """
    try:
        df = pd.read_csv('Online sales1.csv')
    except FileNotFoundError:
        return pd.DataFrame(), []

    product_cols = list(COLOR_MAP.keys())

    # Clean numeric data (Removing commas and quotes)
    cols_to_fix = product_cols + ['Wagers/sales']
    for col in cols_to_fix:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col].astype(str).str.replace(',', '').str.replace('"', ''),
                errors='coerce'
            )

    # Date handling
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce', dayfirst=True)
    df = df.dropna(subset=['Date']).sort_values('Date')

    # Derived Columns
    df['Month'] = df['Date'].dt.month_name()
    df['YearMonth'] = df['Date'].dt.to_period('M').astype(str) # For smooth animations
    df['Total Sales'] = df[product_cols].sum(axis=1)

    return df, product_cols

# ==========================================
# 2. MAIN DASHBOARD FUNCTION
# ==========================================
def main():
    """
    Main function to render the Streamlit application layout and logic.
    """
    st.set_page_config(page_title="AI Sales Assistant", layout="wide", page_icon="🤖")
    df, product_cols = load_data()

    if df.empty:
        st.error("⚠️ Data file not found. Please ensure 'Online sales1.csv' is available.")
        return

    st.title("🤖 AI Sales Data Assistant")
    st.markdown(
        "Use the **Search Insights** bar at the bottom to generate "
        "custom reports, animations, and deep-dive analytics instantly."
    )

    # Top KPI Row
    col1, col2, col3 = st.columns(3)
    total_revenue = df['Total Sales'].sum()
    col1.metric("Total Revenue", f"${total_revenue:,.0f}")
    col2.metric("Best Product", df[product_cols].sum().idxmax())
    col3.metric("Avg Daily Sales", f"${df['Total Sales'].mean():,.0f}")

    # --- PERMANENT TABS FOR QUICK BROWSING ---
    tab1, tab2 = st.tabs(["📊 Performance Overview", "🗄️ Raw Data"])

    with tab1:
        totals = df[product_cols].sum().sort_values(ascending=True).reset_index()
        totals.columns = ['Product', 'Sales']
        fig_total = go.Figure(go.Bar(
            x=totals['Sales'], y=totals['Product'], orientation='h',
            marker_color=[COLOR_MAP.get(p) for p in totals['Product']],
            text=totals['Sales'], texttemplate='%{text:,.0f}', textposition='outside'
        ))
        fig_total.update_layout(
            title="Total Revenue per Product",
            template="plotly_dark",
            height=500,
            transition_duration=500 # Smooth initial loading animation
        )
        st.plotly_chart(fig_total, use_container_width=True)

    with tab2:
        st.dataframe(df, use_container_width=True)

    st.divider()

    # ==========================================
    # 3. INTERACTIVE "PROMPT TO GRAPH" ENGINE
    # ==========================================
    st.subheader("🔍 Search & Analyze")
    user_query = st.text_input(
        "Ask me something (e.g., 'Compare Lotto and Bingo', 'Show Bingo', 'Animate sales')",
        placeholder="Type your question here..."
    )

    if user_query:
        q = user_query.lower()
        st.write("### 📢 Insight Result")

        found_products = [p for p in product_cols if p.lower() in q]

        # CASE 1: PRODUCT COMPARISON
        if "compare" in q or "vs" in q:
            if len(found_products) >= 2:
                p1, p2 = found_products[0], found_products[1]
                sum1, sum2 = df[p1].sum(), df[p2].sum()
                diff = sum1 - sum2
                winner, loser = (p1, p2) if diff > 0 else (p2, p1)
                percent_diff = (abs(diff) / ((sum1 + sum2) / 2)) * 100

                st.info(
                    f"⚖️ **Comparison Insight:** **{winner}** outperforms **{loser}** "
                    f"by **${abs(diff):,.0f}**. That is a **{percent_diff:.1f}%** "
                    "difference in performance between the two products."
                )

                # Animated Cumulative Line Chart
                df_temp = df.copy()
                df_temp[f'{p1}_Cumulative'] = df_temp[p1].cumsum()
                df_temp[f'{p2}_Cumulative'] = df_temp[p2].cumsum()

                fig_comp = px.line(
                    df_temp, x='Date', y=[f'{p1}_Cumulative', f'{p2}_Cumulative'],
                    title=f"Cumulative Growth: {p1} vs {p2}",
                    color_discrete_map={
                        f'{p1}_Cumulative': COLOR_MAP[p1],
                        f'{p2}_Cumulative': COLOR_MAP[p2]
                    }
                )
                fig_comp.update_layout(hovermode="x unified", transition_duration=500)
                st.plotly_chart(fig_comp, use_container_width=True)
            else:
                st.warning("Please mention at least two valid products.")

        # CASE 2: ANIMATED TIME-LAPSE (EVOLUTION)
        elif "animate" in q or "evolution" in q or "time lapse" in q:
            st.success("🎬 **Animation Engine:** Showing evolution of product sales.")

            # Group by YearMonth for animation
            anim_df = df.groupby('YearMonth')[product_cols].sum().reset_index()
            anim_melted = anim_df.melt(
                id_vars='YearMonth', var_name='Product', value_name='Sales'
            )

            # Need max sales for static axes in animation
            max_sales = anim_melted['Sales'].max() * 1.1

            fig_anim = px.bar(
                anim_melted, x="Product", y="Sales", color="Product",
                animation_frame="YearMonth", animation_group="Product",
                range_y=[0, max_sales], color_discrete_map=COLOR_MAP,
                title="Product Evolution Over Time"
            )
            fig_anim.update_layout(template="plotly_dark", showlegend=False)
            st.plotly_chart(fig_anim, use_container_width=True)

        # CASE 3: SPECIFIC PRODUCT DEEP DIVE
        elif len(found_products) == 1 and not any(w in q for w in ["month", "trend", "risk"]):
            p = found_products[0]
            p_sales = df[p].sum()
            contribution = (p_sales / total_revenue) * 100
            best_day = df.loc[df[p].idxmax()]

            st.success(f"🎯 **Deep Dive: {p}**")
            st.markdown(f"""
            - **Total Revenue generated:** ${p_sales:,.0f}
            - **Overall Portfolio Contribution:** {contribution:.1f}% of total sales.
            - **Best Single Day:** {best_day['Date'].strftime('%B %d, %Y')} "
              "with **${best_day[p]:,.0f}** in sales.
            """)

            # Area chart for the specific product
            fig_area = px.area(
                df, x='Date', y=p, title=f"{p} Sales Timeline",
                color_discrete_sequence=[COLOR_MAP[p]]
            )
            fig_area.update_layout(transition_duration=500)
            st.plotly_chart(fig_area, use_container_width=True)

        # CASE 4: MONTHLY PERFORMANCE
        elif "month" in q:
            month_data = df.groupby('Month')[product_cols].sum().reset_index()
            month_data['Total'] = month_data[product_cols].sum(axis=1)
            best_month = month_data.loc[month_data['Total'].idxmax(), 'Month']
            worst_month = month_data.loc[month_data['Total'].idxmin(), 'Month']

            st.success(
                f"📅 **Monthly Insight:** **{best_month}** is currently your strongest "
                f"revenue month, while **{worst_month}** is lagging behind. "
                f"Consider running targeted promotions during {worst_month}."
            )

            melted = month_data.drop(columns='Total').melt(id_vars='Month')
            fig_month = px.bar(
                melted, x='Month', y='value', color='variable',
                title="Monthly Product Breakdown", barmode='stack',
                color_discrete_map=COLOR_MAP
            )
            fig_month.update_layout(template="plotly_dark", transition_duration=500)
            st.plotly_chart(fig_month, use_container_width=True)

        # CASE 5: TREND / MOVING AVERAGE
        elif "trend" in q or "moving average" in q:
            df['7DMA'] = df['Total Sales'].rolling(window=7).mean()
            df['30DMA'] = df['Total Sales'].rolling(window=30).mean()

            st.info(
                "📈 **Trend Insight:** The chart displays 7-day (fast) and 30-day "
                "(slow) moving averages. When the 7-day line crosses above the "
                "30-day line, it indicates an upward momentum in recent sales."
            )

            fig_trend = px.line(
                df, x='Date', y='Total Sales', title="Sales Trend with Moving Averages"
            )
            fig_trend.update_traces(opacity=0.3)
            fig_trend.add_trace(go.Scatter(
                x=df['Date'], y=df['7DMA'], name='7-Day Avg',
                line=dict(color='#00e5ff', width=2)
            ))
            fig_trend.add_trace(go.Scatter(
                x=df['Date'], y=df['30DMA'], name='30-Day Avg',
                line=dict(color='#df20df', width=3)
            ))
            fig_trend.update_layout(transition_duration=500)
            st.plotly_chart(fig_trend, use_container_width=True)

        # CASE 6: RISK / STRUGGLING PRODUCTS
        elif "risk" in q or "worst" in q or "low" in q:
            bottom_3 = df[product_cols].sum().sort_values().head(3)
            total_bottom = bottom_3.sum()

            st.warning(
                f"⚠️ **Risk Analysis:** The products **{', '.join(bottom_3.index)}** "
                f"represent your lowest performers. Combined, they only generated "
                f"**${total_bottom:,.0f}**. You may want to review their marketing."
            )

            fig_risk = px.pie(
                names=bottom_3.index, values=bottom_3.values, hole=0.5,
                title="Revenue Breakdown of Bottom 3 Products",
                color_discrete_map=COLOR_MAP
            )
            fig_risk.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig_risk, use_container_width=True)

        else:
            st.write("🤔 I'm not entirely sure what you're looking for. Try commands like:")
            st.markdown(
                "- **'Animate'** (to see sales grow over time)\n"
                "- **'Bingo'** (or any specific product name for a deep dive)\n"
                "- **'Compare Lotto and Pick 3'**\n"
                "- **'Show Monthly'**\n"
                "- **'Trends'** or **'Risks'**"
            )

# ==========================================
# 4. EXECUTION
# ==========================================
if __name__ == '__main__':
    if runtime.exists():
        main()
    else:
        sys.argv = ["streamlit", "run", sys.argv[0]]
        sys.exit(stcli.main())
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title='E-commerce Sales Dashboard', layout='wide')

# -------------------- Data Loader --------------------
@st.cache_data
def load_data(path='sales_5years.csv'):
    df = pd.read_csv(path, parse_dates=['Order Date'], dayfirst=False)
    # Basic cleaning
    df = df.drop_duplicates()

    # Ensure numeric columns
    for col in ['Quantity', 'Unit Price', 'Revenue']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    # If Revenue missing, compute from Quantity * Unit Price
    if df['Revenue'].sum() == 0 and 'Quantity' in df.columns and 'Unit Price' in df.columns:
        df['Revenue'] = df['Quantity'] * df['Unit Price']

    # 🧹 Clean any invalid or null dates
    df = df[df['Order Date'].notna()]
    df = df[(df['Order Date'].dt.year >= 2020) & (df['Order Date'].dt.year <= 2024)]

    return df


# -------------------- Analyzer --------------------
def compute_kpis(df):
    total_revenue = df['Revenue'].sum()
    total_orders = df['Order ID'].nunique()
    avg_order_value = total_revenue / total_orders if total_orders else 0
    return total_revenue, total_orders, avg_order_value


def top_products(df, n=5):
    return df.groupby('Product')['Revenue'].sum().sort_values(ascending=False).head(n).reset_index()


def sales_by_month(df):
    df_copy = df.copy()
    df_copy['Month'] = df_copy['Order Date'].dt.to_period('M').dt.to_timestamp()
    monthly = df_copy.groupby('Month')['Revenue'].sum().reset_index()
    return monthly


# -------------------- Streamlit UI --------------------
st.title('E-commerce Sales Dashboard')

# Load data
df = load_data()

# ✅ Define strict limits (2020–2024)
min_year = 2020
max_year = 2024
df = df[(df['Order Date'].dt.year >= min_year) & (df['Order Date'].dt.year <= max_year)]

# Sidebar filters
st.sidebar.header('Filters')

# ✅ Safe date limits for input widget
min_date = datetime(min_year, 1, 1).date()
max_date = datetime(max_year, 12, 31).date()

date_range = st.sidebar.date_input(
    'Date range',
    [df['Order Date'].min().date(), df['Order Date'].max().date()],
    min_value=min_date,
    max_value=max_date
)

categories = ['All'] + sorted(df['Category'].dropna().unique().tolist())
selected_category = st.sidebar.selectbox('Category', categories)

regions = ['All'] + sorted(df['Region'].dropna().unique().tolist())
selected_region = st.sidebar.selectbox('Region', regions)

# Apply filters
filtered = df.copy()
if len(date_range) == 2:
    start, end = date_range
    filtered = filtered[
        (filtered['Order Date'].dt.date >= start)
        & (filtered['Order Date'].dt.date <= end)
    ]
if selected_category != 'All':
    filtered = filtered[filtered['Category'] == selected_category]
if selected_region != 'All':
    filtered = filtered[filtered['Region'] == selected_region]

# KPIs
total_revenue, total_orders, avg_order_value = compute_kpis(filtered)
kpi1, kpi2, kpi3 = st.columns(3)
kpi1.metric('Total Revenue', f'₹ {total_revenue:,.2f}')
kpi2.metric('Total Orders', f'{total_orders}')
kpi3.metric('Avg Order Value', f'₹ {avg_order_value:,.2f}')

# Charts
st.subheader('Revenue Over Time')
monthly = sales_by_month(filtered)
if not monthly.empty:
    fig = px.line(monthly, x='Month', y='Revenue', title='Monthly Revenue', markers=True)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info('No data for selected date range.')

st.subheader('Top Products by Revenue')
tp = top_products(filtered, n=10)
if not tp.empty:
    fig2 = px.bar(tp, x='Product', y='Revenue', title='Top Products', text='Revenue')
    fig2.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig2, use_container_width=True)
else:
    st.info('No product data to show.')

st.subheader('Sales by Region')
if 'Region' in filtered.columns and not filtered['Region'].isna().all():
    region_data = filtered.groupby('Region')['Revenue'].sum().reset_index()
    fig3 = px.pie(region_data, values='Revenue', names='Region', title='Revenue Share by Region')
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info('Region data not available.')

# Raw data
with st.expander('Show raw data'):
    st.dataframe(filtered.sort_values('Order Date', ascending=False).reset_index(drop=True))

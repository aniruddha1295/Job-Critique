import os
from dotenv import load_dotenv
import streamlit as st
import pandas as pd
import plotly.express as px
import snowflake.connector

# Load environment variables
load_dotenv()

# Streamlit page setup
st.set_page_config(page_title="Job Analytics Dashboard", layout="wide")
st.title("📊 Job Analytics Dashboard (Snowflake + Plotly)")

# Snowflake config
config = {
    "user": os.getenv("SNOWFLAKE_USER", ""),
    "password": os.getenv("SNOWFLAKE_PASSWORD", ""),
    "account": os.getenv("SNOWFLAKE_ACCOUNT", ""),
    "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE", ""),
    "database": os.getenv("SNOWFLAKE_DATABASE", ""),
    "schema": os.getenv("SNOWFLAKE_SCHEMA", "")
}

# Connect to Snowflake
@st.cache_resource
def connect_snowflake():
    try:
        return snowflake.connector.connect(**config)
    except Exception as e:
        st.sidebar.warning(f"⚠️ Snowflake Connection Failed: {str(e)[:100]}...")
        st.sidebar.info("💡 Running in local Mock/Demo Data Mode for preview.")
        return None

conn = connect_snowflake()

# Run SQL query and return DataFrame
@st.cache_data(ttl=300)
def run_query(query):
    if conn is None:
        # Return mock data based on query structure to ensure the dashboard still loads
        q_lower = query.lower()
        if "job_posting_trends" in q_lower:
            return pd.DataFrame({
                "POSTING_MONTH": pd.date_range(start="2025-01-01", periods=12, freq="ME").strftime("%Y-%m"),
                "JOB_COUNT": [4200, 4500, 4900, 5300, 5800, 6200, 6000, 5900, 6400, 6800, 7100, 7500]
            })
        elif "company_job_counts" in q_lower:
            return pd.DataFrame({
                "COMPANY": ["Google", "Amazon", "Microsoft", "Meta", "TCS", "Accenture", "Infosys", "Netflix", "Apple", "Salesforce"],
                "JOB_COUNT": [2850, 2420, 2100, 1850, 1600, 1420, 1150, 980, 850, 720]
            })
        elif "industry_analysis" in q_lower:
            return pd.DataFrame({
                "INDUSTRY": ["Information Technology", "Financial Services", "Healthcare", "E-commerce", "Education", "Manufacturing", "Entertainment", "Retail", "Telecommunications", "Automotive"],
                "JOB_COUNT": [8400, 6200, 5800, 4900, 3200, 2800, 2400, 2100, 1800, 1500]
            })
        elif "remote_flag" in q_lower:
            return pd.DataFrame({
                "WORK_TYPE": ["Remote", "On-site"],
                "JOB_COUNT": [29250, 35750]
            })
        elif "experience_level" in q_lower:
            return pd.DataFrame({
                "EXPERIENCE_LEVEL": ["Entry-level", "Mid-level", "Senior-level", "Director / Executive"],
                "JOB_COUNT": [15000, 30000, 18000, 2000]
            })
        return pd.DataFrame()

    cur = conn.cursor()
    try:
        cur.execute(query)
        results = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
        return pd.DataFrame(results, columns=columns)
    finally:
        cur.close()

# 1️⃣ Job Posting Trends Over Time
st.subheader("📅 Job Posting Trends Over Time")
job_trends_df = run_query("SELECT posting_month, job_count FROM job_posting_trends ORDER BY posting_month")
fig1 = px.line(job_trends_df, x='POSTING_MONTH', y='JOB_COUNT', markers=True)
st.plotly_chart(fig1, use_container_width=True)

# 2️⃣ Top 10 Companies by Job Count
st.subheader("🏢 Top 10 Companies by Job Count")
top_companies_df = run_query("""
    SELECT company, job_count
    FROM company_job_counts
    ORDER BY job_count DESC
    LIMIT 10
""")
fig2 = px.bar(top_companies_df, x='JOB_COUNT', y='COMPANY', orientation='h', color='COMPANY', title="Top Companies")
st.plotly_chart(fig2, use_container_width=True)

# 3️⃣ Top 10 Industries by Job Count
st.subheader("🏭 Top 10 Industries by Job Count")
top_industries_df = run_query("""
    SELECT industry, job_count
    FROM industry_analysis
    ORDER BY job_count DESC
    LIMIT 10
""")
fig3 = px.bar(top_industries_df, x='JOB_COUNT', y='INDUSTRY', orientation='h', color='INDUSTRY', title="Top Industries")
st.plotly_chart(fig3, use_container_width=True)

# 4️⃣ Remote vs. On-site Distribution
st.subheader("🌐 Remote vs On-site Job Distribution")
remote_work_df = run_query("""
    SELECT
        CASE WHEN remote_flag = TRUE THEN 'Remote' ELSE 'On-site' END AS work_type,
        COUNT(*) AS job_count
    FROM raw_jobs
    GROUP BY work_type
""")
fig4 = px.pie(remote_work_df, names='WORK_TYPE', values='JOB_COUNT', title='Remote vs. On-site Jobs', hole=0.4)
st.plotly_chart(fig4, use_container_width=True)

# 5️⃣ Experience Level Distribution
st.subheader("🧠 Experience Level Distribution")
experience_df = run_query("""
    SELECT
        experience_level,
        COUNT(*) AS job_count
    FROM raw_jobs
    GROUP BY experience_level
    ORDER BY job_count DESC
""")
fig5 = px.bar(experience_df, x='JOB_COUNT', y='EXPERIENCE_LEVEL', orientation='h',
              color='EXPERIENCE_LEVEL', title="Job Count by Experience Level")
st.plotly_chart(fig5, use_container_width=True)

# Close connection on app exit
if conn is not None:
    conn.close()
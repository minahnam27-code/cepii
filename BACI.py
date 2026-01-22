import streamlit as st
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import plotly.express as px

# 페이지 설정
st.set_page_config(page_title="Korea Export Analysis Dashboard", layout="wide")

@st.cache_data
def load_data():
    # 데이터 로드
    baci_hs = pd.read_csv("./baci_korea_only.csv")
    baci_country = pd.read_csv("./country_codes_V202501.csv")
    
    # 전처리
    baci_country = baci_country.rename(columns={'country_code': 'j'})
    baci_merged = pd.merge(baci_hs, baci_country, on='j')
    baci_merged = baci_merged[['t', 'i', 'country_name', 'k', 'v', 'q']]
    baci_merged = baci_merged.rename(columns={'country_name': 'j'})
    baci_merged['i'] = baci_merged['i'].replace(410, 'Korea')
    
    # 랜덤 연도 생성 (실습용 데이터가 부족할 경우를 대비)
    year_list = [2021, 2022, 2023]
    if 't' not in baci_merged.columns or baci_merged['t'].nunique() < 2:
        baci_merged["t"] = np.random.choice(year_list, size=len(baci_merged))
    
    return baci_merged

# 데이터 불러오기
df = load_data()

# --- 사이드바: 필터 설정 ---
st.sidebar.header("🔍 검색 필터")

# 1. 연도 선택
all_years = sorted(df['t'].unique())
selected_years = st.sidebar.multiselect("📅 연도 선택", options=all_years, default=all_years)

# 2. 수입 국가 선택
all_countries = sorted(df['j'].unique())
# 기본값으로 상위 수출국 일부를 선택해둡니다.
selected_countries = st.sidebar.multiselect("🌍 수입 국가 선택", options=all_countries, default=all_countries[:15])

# 데이터 필터링 적용
filtered_df = df[(df['t'].isin(selected_years)) & (df['j'].isin(selected_countries))]

# --- 메인 대시보드 ---
st.title("📈 대한민국 수출 데이터 분석 대시보드")
st.markdown("선택한 연도와 국가에 따른 실시간 수출 지표입니다.")

# --- 상단 지표 (Metrics) ---
if not filtered_df.empty:
    col1, col2, col3, col4 = st.columns(4)
    
    total_v = filtered_df['v'].sum()
    total_q = filtered_df['q'].sum()
    
    # 최대 수입국 계산
    top_country_row = filtered_df.groupby('j')['v'].sum().sort_values(ascending=False)
    top_country_name = top_country_row.index[0]
    top_country_val = top_country_row.values[0]

    with col1:
        st.metric("총 수출액 (v)", f"${total_v:,.0f} K")
    with col2:
        st.metric("총 수출 중량 (q)", f"{total_q:,.0f}")
    with col3:
        st.metric("🥇 최대 수입국", top_country_name)
    with col4:
        st.metric("최대 수입액", f"${top_country_val:,.0f} K")
else:
    st.warning("선택된 조건에 맞는 데이터가 없습니다.")

st.divider()

# --- 차트 영역 ---
row1_col1, row1_col2 = st.columns(2)

with row1_col1:
    st.subheader("📅 연도별 수출 총액 추이")
    yearly_v = filtered_df.groupby('t')['v'].sum().reset_index()
    fig, ax = plt.subplots(figsize=(8, 5))
    # 밝고 시원한 파란색
    sns.barplot(data=yearly_v, x='t', y='v', palette="Blues_r", ax=ax)
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, p: format(int(x), ',')))
    plt.xticks(fontsize=10)
    st.pyplot(fig)

with row1_col2:
    st.subheader("🚩 국가별 수출 순위 (Top 10)")
    top_10 = filtered_df.groupby('j')['v'].sum().sort_values(ascending=False).head(10).reset_index()
    fig, ax = plt.subplots(figsize=(8, 5))
    # 밝은 파스텔 테마
    sns.barplot(data=top_10, x='v', y='j', palette="pastel", ax=ax)
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, p: format(int(x), ',')))
    st.pyplot(fig)

st.divider()

# --- 트리맵 & 히트맵 ---
st.subheader("🗺️ 지역별 수출 비중")
fig_tree = px.treemap(filtered_df.groupby('j')['v'].sum().reset_index(), 
                      path=['j'], 
                      values='v',
                      color='v',
                      color_continuous_scale='Mint', # 밝고 깨끗한 민트색 테마
                      title='국가별 수출액 비중')
st.plotly_chart(fig_tree, use_container_width=True)

st.divider()

# --- 상세 데이터 테이블 (Raw Data) ---
st.subheader("📄 상세 수출 데이터")
st.markdown("필터링된 결과의 상세 내역입니다. 표의 헤더를 클릭해 정렬할 수 있습니다.")

# 가독성을 위해 컬럼명 변경 후 출력
display_df = filtered_df.copy()
display_df.columns = ['연도(t)', '수출국(i)', '수입국(j)', 'HS코드(k)', '수출액(v)', '수출중량(q)']
st.dataframe(display_df.sort_values(by='수출액(v)', ascending=False), use_container_width=True)

# 다운로드 버튼 추가
csv = display_df.to_csv(index=False).encode('utf-8-sig')
st.download_button(
    label="📥 상세 데이터 CSV 다운로드",
    data=csv,
    file_name='korea_export_detail.csv',
    mime='text/csv',
)
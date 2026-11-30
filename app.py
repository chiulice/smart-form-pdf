import streamlit as st
from datetime import date
from pdf_generator import generate_fixed_pdf

# 1. 頁面基礎配置
st.set_page_config(
    page_title="標準化業務申請與評估系統",
    page_icon="📋",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# 2. 輕量通行密碼鎖（讀取 st.secrets，預設為 1234）
def check_auth() -> bool:
    # 讀取 secrets 設定，無設定時預設 1234
    try:
        correct_password = st.secrets.get("auth", {}).get("password", "1234")
    except Exception:
        correct_password = "1234"
        
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    if st.session_state["authenticated"]:
        return True

    # 門禁登入卡片
    st.markdown("""
        <div style="text-align: center; margin-top: 40px; margin-bottom: 25px;">
            <h2 style="color: #1E3A8A; margin-bottom: 8px;">🔐 個人輕量版・業務表單系統</h2>
            <p style="color: #64748B; font-size: 14px;">請輸入通關密碼以開啟申請單據功能</p>
        </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("auth_form", clear_on_submit=False):
            password_input = st.text_input("通關密碼", type="password", placeholder="請輸入密碼 (預設: 1234)")
            submit_btn = st.form_submit_button("進入系統", use_container_width=True, type="primary")
            
            if submit_btn:
                if password_input == correct_password:
                    st.session_state["authenticated"] = True
                    st.success("密碼驗證成功，載入系統中...")
                    st.rerun()
                else:
                    st.error("密碼錯誤，請重新確認！")
    return False

# 門禁檢查未通過時中斷後續邏輯
if not check_auth():
    st.stop()

# 3. 系統主畫面
# 頂部功能條
header_col1, header_col2 = st.columns([4, 1])
with header_col1:
    st.title("📋 標準化業務申請／評估單")
    st.caption("防呆網頁填單與固定版面 A4 PDF 自動生成系統")
with header_col2:
    st.write("")
    if st.button("🔒 登出系統", use_container_width=True):
        st.session_state["authenticated"] = False
        st.session_state.pop("generated_pdf", None)
        st.session_state.pop("pdf_filename", None)
        st.rerun()

st.divider()

# 4. 表單區域（防呆設計：完全隔離版面，僅收集結構化資料）
with st.form("business_form"):
    st.subheader("1. 申請基本資訊")
    row1_c1, row1_c2 = st.columns(2)
    with row1_c1:
        fill_date = st.date_input("填表日期 *", value=date.today())
    with row1_c2:
        applicant_name = st.text_input("填表人姓名 *", placeholder="請輸入填表人姓名", max_chars=20)

    st.subheader("2. 案件與客戶資訊")
    row2_c1, row2_c2 = st.columns(2)
    with row2_c1:
        case_category = st.selectbox(
            "案件類別 *",
            options=["專案採購", "系統整合與客製", "技術支援與顧問", "硬體維護保固", "教育訓練", "其他專案"]
        )
    with row2_c2:
        urgency_level = st.radio(
            "緊急程度 *",
            options=["一般 (常態審核)", "緊急 (3日內需回覆)", "特急 (當日核定)"],
            horizontal=True
        )

    client_name = st.text_input("客戶／對象名稱 *", placeholder="例：台北市政府資訊局 / 國泰世華銀行", max_chars=50)

    st.subheader("3. 預算與說明事項")
    estimated_amount = st.number_input(
        "預估金額 (萬元) *",
        min_value=0.0,
        max_value=999999.0,
        value=10.0,
        step=0.5,
        format="%.2f",
        help="單位為新台幣萬元，填入純數值即可"
    )

    remarks = st.text_area(
        "補充說明與備註事項",
        placeholder="請條列說明業務背景、交付期程預估或特殊考量（至多 400 字）...",
        height=140,
        max_chars=400
    )

    st.markdown("<small style='color: #64748B;'>標示 * 為必填欄位，送出前系統將進行防呆驗證。</small>", unsafe_allow_html=True)
    st.write("")
    
    generate_btn = st.form_submit_button("🚀 產出固定版面 PDF 單據", type="primary", use_container_width=True)

# 5. 防呆檢驗與兩段式生成/下載機制
if generate_btn:
    errors = []
    if not applicant_name or not applicant_name.strip():
        errors.append("請填寫「填表人姓名」！")
    if not client_name or not client_name.strip():
        errors.append("請填寫「客戶／對象名稱」！")
    if estimated_amount < 0:
        errors.append("「預估金額」不得為負數！")

    if errors:
        for err in errors:
            st.error(f"⚠️ {err}")
    else:
        with st.spinner("正在精準排版並繪製固定版面 PDF..."):
            form_payload = {
                "fill_date": fill_date.strftime("%Y-%m-%d"),
                "applicant_name": applicant_name.strip(),
                "case_category": case_category,
                "urgency_level": urgency_level,
                "client_name": client_name.strip(),
                "estimated_amount": estimated_amount,
                "remarks": remarks.strip()
            }
            try:
                pdf_bytes = generate_fixed_pdf(form_payload)
                safe_client = "".join([c for c in client_name if c.isalnum() or c in ("-", "_")])[:12]
                filename = f"業務評估單_{fill_date.strftime('%Y%m%d')}_{safe_client}.pdf"
                
                # 存入 session_state 供下載
                st.session_state["generated_pdf"] = pdf_bytes
                st.session_state["pdf_filename"] = filename
                st.session_state["pdf_ready"] = True
                st.success("✅ PDF 單據生成成功！請於下方確認並下載。")
            except Exception as e:
                st.error(f"❌ 產出 PDF 發生異常：{str(e)}")

# 兩段式下載區域
if st.session_state.get("pdf_ready", False) and st.session_state.get("generated_pdf"):
    st.divider()
    st.markdown("### 📥 下載專區")
    d_col1, d_col2 = st.columns([3, 1])
    with d_col1:
        st.info(f"📄 檔案已準備就緒：**{st.session_state['pdf_filename']}**")
    with d_col2:
        st.download_button(
            label="⬇️ 立即下載 PDF",
            data=st.session_state["generated_pdf"],
            file_name=st.session_state["pdf_filename"],
            mime="application/pdf",
            type="primary",
            use_container_width=True
        )

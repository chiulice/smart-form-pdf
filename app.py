import streamlit as st
from datetime import datetime, date, timezone, timedelta
import hashlib
from pdf_generator import generate_fixed_pdf

# 台灣時區設定 UTC+8
TAIWAN_TZ = timezone(timedelta(hours=8))

# 1. 頁面基礎配置
st.set_page_config(
    page_title="標準化業務申請與評估系統",
    page_icon="📋",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# 2. 動態密碼與門禁驗證邏輯
def get_today_tw_str() -> str:
    """取得台灣時區今日日期字串 (YYYY-MM-DD)"""
    return datetime.now(TAIWAN_TZ).strftime("%Y-%m-%d")

def compute_daily_dynamic_code(salt: str, date_str: str) -> str:
    """使用 SHA-256 依據 salt 與今日日期計算 6 碼大寫動態密碼"""
    seed = f"{salt}_{date_str}"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:6].upper()

def get_auth_config():
    """讀取 st.secrets 中的認證設定（若未設定則提供預設開發範例）"""
    try:
        auth_sec = st.secrets.get("auth", {})
    except Exception:
        auth_sec = {}
        
    salt = auth_sec.get("secret_salt", "SmartFormSalt2026")
    admin_code = auth_sec.get("admin_code", "ADMIN-888")
    admin_password = auth_sec.get("admin_password", "admin888")
    
    # 使用者列表字典：{"USER001": {"name": "測試員工A", "expires_at": "2026-12-31"}}
    # 支援 [auth.users] 或頂層 [users]
    users = auth_sec.get("users")
    if users is None:
        try:
            users = st.secrets.get("users")
        except Exception:
            users = None
    if users is None:
        users = {
            "VIP-001": {"name": "核心專案代表", "expires_at": "2029-12-31"},
            "DEMO-USER": {"name": "試用訪客", "expires_at": "2026-12-31"}
        }
    
    return salt, admin_code, admin_password, users

def verify_credentials(user_id_input: str, password_input: str):
    """
    分流驗證邏輯：
    - 系統管理員 (admin_code)：直接比對固定主密碼 (admin_password)，無須計算每日動態密碼
    - 一般受邀使用者 (users)：嚴格核對 1. 編號存在 2. 未超過到期日 (UTC+8) 3. 今日 6 碼動態密碼
    """
    salt, admin_code, admin_password, users = get_auth_config()
    today_str = get_today_tw_str()
    today_dt = datetime.strptime(today_str, "%Y-%m-%d").date()
    expected_code = compute_daily_dynamic_code(salt, today_str)

    uid = user_id_input.strip()
    pwd_raw = password_input.strip()

    # 1. 系統管理員分流驗證：允許直接使用固定主密碼登入
    if uid.upper() == str(admin_code).strip().upper():
        if pwd_raw == str(admin_password).strip():
            user_info = {"name": "系統管理員", "expires_at": "永久有效"}
            return True, "驗證成功", user_info, True
        return False, "❌ 管理員主密碼錯誤，請重新確認！", None, False

    # 2. 一般受邀使用者：核對編號是否存在於清單中（大小寫不敏感）
    matched_key = None
    for k in users.keys():
        if k.strip().upper() == uid.upper():
            matched_key = k
            break
            
    if not matched_key:
        return False, "❌ 查無此「專屬編號」，請洽詢系統管理員獲取授權。", None, False

    user_info = users[matched_key]
    if isinstance(user_info, str):
        exp_date_str = user_info
        display_name = matched_key
    elif isinstance(user_info, dict) or hasattr(user_info, "get"):
        exp_date_str = user_info.get("expires_at", "2099-12-31")
        display_name = user_info.get("name", matched_key)
    else:
        exp_date_str = "2099-12-31"
        display_name = matched_key

    # 3. 檢查到期日（比對台灣時間當日）
    try:
        exp_dt = datetime.strptime(exp_date_str, "%Y-%m-%d").date()
        if today_dt > exp_dt:
            return False, f"⚠️ 該專屬編號已於 {exp_date_str} 截止授權，無法進入系統！", None, False
    except ValueError:
        pass  # 格式非 YYYY-MM-DD 則略過或視為永久有效

    # 4. 嚴格檢查今日 6 碼動態密碼（每日 00:00 自動更換）
    if pwd_raw.upper() != expected_code:
        return False, "❌ 今日動態密碼錯誤或已失效，請確認輸入（不分大小寫）。", None, False

    return True, "驗證成功", {"name": display_name, "expires_at": exp_date_str}, False

# 3. 雙欄位門禁卡片
def check_auth() -> bool:
    if "auth_user" not in st.session_state:
        st.session_state["auth_user"] = None

    if st.session_state["auth_user"] is not None:
        return True

    st.markdown("""
        <div style="text-align: center; margin-top: 30px; margin-bottom: 20px;">
            <h2 style="color: #1E3A8A; margin-bottom: 6px;">🔐 標準化業務表單系統・三合一動態門禁</h2>
            <p style="color: #64748B; font-size: 14px;">請輸入您的授權編號與通行密碼</p>
        </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2.4, 1])
    with col2:
        with st.form("dynamic_auth_form", clear_on_submit=False):
            user_id_input = st.text_input(
                "專屬編號 (User ID / Admin Code)",
                placeholder="例如：VIP-001 或管理員編號",
                help="請輸入分配給您的專屬編號"
            )
            dynamic_code_input = st.text_input(
                "今日動態密碼 (6碼) ／ 管理員主密碼",
                type="password",
                placeholder="受邀人請輸入今日 6 碼動態碼；管理員請輸入主密碼",
                help="一般用戶每日 00:00 (UTC+8) 自動換新；管理員可直接使用固定主密碼登入"
            )
            submit_btn = st.form_submit_button("驗證身分並開啟表單", use_container_width=True, type="primary")

            if submit_btn:
                if not user_id_input or not dynamic_code_input:
                    st.error("⚠️ 請完整輸入「專屬編號」與「密碼」！")
                else:
                    success, msg, u_info, is_admin = verify_credentials(user_id_input, dynamic_code_input)
                    if success:
                        st.session_state["auth_user"] = {
                            "user_id": user_id_input.strip().upper(),
                            "name": u_info.get("name", user_id_input),
                            "expires_at": u_info.get("expires_at", ""),
                            "is_admin": is_admin
                        }
                        st.success("✅ 身分驗證通過，正在載入申請表單...")
                        st.rerun()
                    else:
                        st.error(msg)
                        
        st.caption("ℹ️ 本系統採用時效溯源防偽機制，一般用戶每日 00:00 自動更換動態密碼。")
    return False

# 門禁檢查未通過時中斷後續邏輯
if not check_auth():
    st.stop()

# 4. 系統主畫面（登入後）
current_user = st.session_state["auth_user"]
salt, admin_code, _, _ = get_auth_config()
today_str = get_today_tw_str()
today_dynamic_code = compute_daily_dynamic_code(salt, today_str)

# 管理員便利提示條
if current_user.get("is_admin", False):
    st.info(
        f"👑 **【管理員控制台通知】** 今日動態密碼：`{today_dynamic_code}` "
        f"（日期：{today_str} UTC+8 ｜ 可直接點擊複製發給受邀夥伴）"
    )

# 頂部功能條
header_col1, header_col2 = st.columns([3.8, 1.2])
with header_col1:
    st.title("📋 標準化業務申請／評估單")
    st.caption(f"登入身分：**{current_user['user_id']}**（{current_user['name']}）｜ 授權有效至：{current_user['expires_at']}")
with header_col2:
    st.write("")
    if st.button("🔒 登出系統", use_container_width=True):
        st.session_state["auth_user"] = None
        st.session_state.pop("generated_pdf", None)
        st.session_state.pop("pdf_filename", None)
        st.rerun()

st.divider()

# 5. 表單區域（防呆設計：完全隔離版面，僅收集結構化資料）
with st.form("business_form"):
    st.subheader("1. 申請基本資訊")
    row1_c1, row1_c2 = st.columns(2)
    with row1_c1:
        fill_date = st.date_input("填表日期 *", value=date.today())
    with row1_c2:
        applicant_name = st.text_input(
            "填表人姓名 *",
            value=current_user["name"] if current_user["name"] != current_user["user_id"] else "",
            placeholder="請輸入填表人姓名",
            max_chars=20
        )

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

    st.markdown(
        f"<small style='color: #64748B;'>標示 * 為必填欄位。單據產出時將自動浮水印與頁尾壓印「授權編號：{current_user['user_id']}」以利稽核溯源。</small>",
        unsafe_allow_html=True
    )
    st.write("")
    
    generate_btn = st.form_submit_button("🚀 產出固定版面 PDF 單據", type="primary", use_container_width=True)

# 6. 防呆檢驗與兩段式生成/下載機制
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
        with st.spinner("正在排版並加入授權溯源浮水印..."):
            form_payload = {
                "fill_date": fill_date.strftime("%Y-%m-%d"),
                "applicant_name": applicant_name.strip(),
                "case_category": case_category,
                "urgency_level": urgency_level,
                "client_name": client_name.strip(),
                "estimated_amount": estimated_amount,
                "remarks": remarks.strip(),
                "user_id": current_user["user_id"]  # 傳遞使用者編號給 PDF 引擎
            }
            try:
                pdf_bytes = generate_fixed_pdf(form_payload, user_id=current_user["user_id"])
                safe_client = "".join([c for c in client_name if c.isalnum() or c in ("-", "_")])[:12]
                filename = f"業務評估單_{fill_date.strftime('%Y%m%d')}_{safe_client}_{current_user['user_id']}.pdf"
                
                st.session_state["generated_pdf"] = pdf_bytes
                st.session_state["pdf_filename"] = filename
                st.session_state["pdf_ready"] = True
                st.success(f"✅ PDF 單據生成成功（已壓印授權編號：{current_user['user_id']}）！請於下方確認並下載。")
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

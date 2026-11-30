import os
from datetime import datetime, timezone, timedelta
from fpdf import FPDF

# 設定台灣時區 UTC+8
TAIWAN_TZ = timezone(timedelta(hours=8))

class BusinessReportPDF(FPDF):
    """固定版面 A4 業務申請與評估單 PDF 生成器（含浮水印與授權編號溯源）"""
    
    def __init__(self, font_path: str, bold_font_path: str = None, user_id: str = "SYSTEM"):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=False, margin=15)
        self.font_path = font_path
        self.bold_font_path = bold_font_path if bold_font_path and os.path.exists(bold_font_path) else font_path
        self.user_id = str(user_id).strip() if user_id else "SYSTEM"
        self.generated_time_str = datetime.now(TAIWAN_TZ).strftime("%Y-%m-%d %H:%M:%S")
        
        # 註冊繁體中文字型
        self.add_font("NotoSansTC", "", self.font_path)
        self.add_font("NotoSansTC", "B", self.bold_font_path)
        
    def header(self):
        # 1. 底層防偽傾斜浮水印（溯源追蹤）
        with self.rotation(35, x=105, y=148):
            self.set_font("NotoSansTC", "B", 26)
            # 極淡灰水印色，不影響前景色閱讀
            self.set_text_color(230, 235, 243)
            wm_text = f"授權編號：{self.user_id} ｜ 內部專用"
            self.text(32, 142, wm_text)
            self.set_font("NotoSansTC", "", 14)
            self.set_text_color(238, 242, 246)
            self.text(48, 155, f"產出時間：{self.generated_time_str} (UTC+8)")

        # 2. 頂部裝飾條
        self.set_fill_color(30, 64, 120)  # 深商務藍
        self.rect(0, 0, 210, 8, "F")
        
        # 3. 大標題
        self.set_font("NotoSansTC", "B", 18)
        self.set_text_color(30, 41, 59)
        self.set_y(15)
        self.cell(0, 10, "標準化業務申請／評估單", border=0, align="C", new_x="LMARGIN", new_y="NEXT")
        
        # 4. 副標題 / 識別標記
        self.set_font("NotoSansTC", "", 9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 5, "BUSINESS APPLICATION & EVALUATION FORM", border=0, align="C", new_x="LMARGIN", new_y="NEXT")
        
        # 5. 分隔線
        self.set_draw_color(203, 213, 225)
        self.set_line_width(0.6)
        self.line(15, 33, 195, 33)
        self.set_y(38)

    def footer(self):
        # 頁尾分隔線
        self.set_y(-20)
        self.set_draw_color(226, 232, 240)
        self.set_line_width(0.4)
        self.line(15, 277, 195, 277)
        
        # 授權編號溯源、產出時間（台灣時區 UTC+8）與系統識別
        self.set_y(-18)
        self.set_font("NotoSansTC", "", 8)
        self.set_text_color(140, 150, 165)
        self.set_x(15)
        info_str = f"授權編號：{self.user_id} ｜ 產出時間 (UTC+8)：{self.generated_time_str} ｜ 系統自動存檔防呆單據"
        self.cell(140, 5, info_str, border=0, align="L")
        
        # 頁碼
        self.set_x(155)
        self.cell(40, 5, f"頁碼 {self.page_no()} / {{nb}}", border=0, align="R")


def generate_fixed_pdf(form_data: dict, user_id: str = "SYSTEM") -> bytes:
    """
    將表單資料精準繪製於固定版面 A4 PDF 中，並回傳 bytes。
    
    支援欄位：
    - fill_date: 填表日期
    - applicant_name: 填表人姓名
    - case_category: 案件類別
    - client_name: 客戶／對象名稱
    - estimated_amount: 預估金額 (萬元)
    - urgency_level: 緊急程度
    - remarks: 補充說明與備註事項
    - user_id: 授權登入編號（用於頁尾與浮水印溯源）
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    font_path = os.path.join(current_dir, "assets", "fonts", "NotoSansTC-Regular.ttf")
    bold_font_path = os.path.join(current_dir, "assets", "fonts", "NotoSansTC-Bold.ttf")
    
    if not os.path.exists(font_path):
        raise FileNotFoundError(f"找不到必要字型檔：{font_path}")
        
    actual_user_id = form_data.get("user_id", user_id)
    pdf = BusinessReportPDF(font_path=font_path, bold_font_path=bold_font_path, user_id=actual_user_id)
    pdf.alias_nb_pages()
    pdf.add_page()
    
    # 版面設定 (A4: 210mm x 297mm，內容寬度 180mm，邊距 15mm)
    left_margin = 15.0
    start_y = 38.0
    total_width = 180.0
    
    # 欄寬設計 (A/B 雙欄對稱設計)
    label_w1 = 32.0
    val_w1 = 58.0
    label_w2 = 32.0
    val_w2 = 58.0
    row_height = 10.0
    
    pdf.set_y(start_y)
    
    # 樣式定義輔助函數
    def draw_row_2col(l1_text, v1_text, l2_text, v2_text):
        y = pdf.get_y()
        # Col 1 Label
        pdf.set_xy(left_margin, y)
        pdf.set_fill_color(241, 245, 249)  # 淺灰底
        pdf.set_text_color(51, 65, 85)
        pdf.set_font("NotoSansTC", "B", 9.5)
        pdf.set_draw_color(203, 213, 225)
        pdf.cell(label_w1, row_height, l1_text, border=1, align="C", fill=True)
        
        # Col 1 Value
        pdf.set_xy(left_margin + label_w1, y)
        pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(15, 23, 42)
        pdf.set_font("NotoSansTC", "", 9.5)
        pdf.cell(val_w1, row_height, f"  {v1_text}", border=1, align="L", fill=True)
        
        # Col 2 Label
        pdf.set_xy(left_margin + label_w1 + val_w1, y)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_text_color(51, 65, 85)
        pdf.set_font("NotoSansTC", "B", 9.5)
        pdf.cell(label_w2, row_height, l2_text, border=1, align="C", fill=True)
        
        # Col 2 Value
        pdf.set_xy(left_margin + label_w1 + val_w1 + label_w2, y)
        pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(15, 23, 42)
        pdf.set_font("NotoSansTC", "", 9.5)
        pdf.cell(val_w2, row_height, f"  {v2_text}", border=1, align="L", fill=True)
        
        pdf.set_y(y + row_height)

    def draw_row_1col(l_text, v_text):
        y = pdf.get_y()
        full_val_w = total_width - label_w1
        
        pdf.set_xy(left_margin, y)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_text_color(51, 65, 85)
        pdf.set_font("NotoSansTC", "B", 9.5)
        pdf.set_draw_color(203, 213, 225)
        pdf.cell(label_w1, row_height, l_text, border=1, align="C", fill=True)
        
        pdf.set_xy(left_margin + label_w1, y)
        pdf.set_fill_color(255, 255, 255)
        pdf.set_text_color(15, 23, 42)
        pdf.set_font("NotoSansTC", "", 9.5)
        pdf.cell(full_val_w, row_height, f"  {v_text}", border=1, align="L", fill=True)
        
        pdf.set_y(y + row_height)

    # 1. 填表日期 & 填表人姓名
    date_val = str(form_data.get("fill_date", ""))
    applicant_val = str(form_data.get("applicant_name", ""))
    draw_row_2col("填表日期", date_val, "填表人姓名", applicant_val)
    
    # 2. 案件類別 & 緊急程度
    category_val = str(form_data.get("case_category", ""))
    urgency_val = str(form_data.get("urgency_level", ""))
    draw_row_2col("案件類別", category_val, "緊急程度", urgency_val)
    
    # 3. 客戶／對象名稱
    client_val = str(form_data.get("client_name", ""))
    draw_row_1col("客戶／對象名稱", client_val)
    
    # 4. 預估金額 (萬元)
    amount_raw = form_data.get("estimated_amount", 0.0)
    try:
        amount_num = float(amount_raw)
        amount_val = f"{amount_num:,.2f} 萬元 (新台幣)"
    except (ValueError, TypeError):
        amount_val = f"{amount_raw} 萬元"
    draw_row_1col("預估金額", amount_val)

    # 5. 補充說明與備註事項（固定高度多行區塊，避免版面破裂）
    notes_y = pdf.get_y()
    notes_box_h = 75.0  # 固定高度 75mm
    full_val_w = total_width - label_w1
    
    # 備註標籤
    pdf.set_xy(left_margin, notes_y)
    pdf.set_fill_color(241, 245, 249)
    pdf.set_text_color(51, 65, 85)
    pdf.set_font("NotoSansTC", "B", 9.5)
    pdf.set_draw_color(203, 213, 225)
    pdf.cell(label_w1, notes_box_h, "補充說明與備註", border=1, align="C", fill=True)
    
    # 備註內容框外框背景
    pdf.set_xy(left_margin + label_w1, notes_y)
    pdf.set_fill_color(255, 255, 255)
    pdf.rect(left_margin + label_w1, notes_y, full_val_w, notes_box_h, "DF")
    
    # 內縮繪製多行內容
    remarks_text = str(form_data.get("remarks", "")).strip()
    if not remarks_text:
        remarks_text = "（無特別備註）"
    
    inner_pad = 3.0
    pdf.set_xy(left_margin + label_w1 + inner_pad, notes_y + inner_pad)
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("NotoSansTC", "", 9.5)
    # 在固定安全範圍內自動換行
    pdf.multi_cell(
        w=full_val_w - (inner_pad * 2),
        h=6.0,
        text=remarks_text,
        border=0,
        align="L"
    )

    # 6. 固定三欄簽核框（位於頁面固定下半部）
    sign_y = 195.0
    sign_box_w = total_width / 3.0  # 60mm 一欄
    sign_header_h = 9.0
    sign_content_h = 42.0
    
    sign_roles = ["申請人確認", "單位主管審核", "歸檔核章"]
    sign_tips = ["（簽名 / 蓋章）", "（簽名 / 批示）", "（權責單位歸檔戳記）"]
    
    # 簽核區塊標題條
    pdf.set_xy(left_margin, sign_y - 8.0)
    pdf.set_font("NotoSansTC", "B", 9.0)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(total_width, 6.0, "■ 權責簽核流程專用區（請於指定欄位手寫簽名或用印）", border=0, align="L")
    
    for i, (role, tip) in enumerate(zip(sign_roles, sign_tips)):
        box_x = left_margin + (i * sign_box_w)
        
        # 欄位標題
        pdf.set_xy(box_x, sign_y)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_text_color(51, 65, 85)
        pdf.set_font("NotoSansTC", "B", 10.0)
        pdf.set_draw_color(203, 213, 225)
        pdf.cell(sign_box_w, sign_header_h, role, border=1, align="C", fill=True)
        
        # 簽名留白框
        pdf.set_xy(box_x, sign_y + sign_header_h)
        pdf.set_fill_color(255, 255, 255)
        pdf.cell(sign_box_w, sign_content_h, "", border=1, align="C", fill=True)
        
        # 簽名底部提示文字與日期線
        pdf.set_xy(box_x, sign_y + sign_header_h + sign_content_h - 13.0)
        pdf.set_font("NotoSansTC", "", 8.0)
        pdf.set_text_color(160, 174, 192)
        pdf.cell(sign_box_w, 4.0, tip, border=0, align="C")
        
        pdf.set_xy(box_x, sign_y + sign_header_h + sign_content_h - 7.0)
        pdf.cell(sign_box_w, 4.0, "日期：  年  月  日", border=0, align="C")

    # 產出 PDF bytes
    return bytes(pdf.output())

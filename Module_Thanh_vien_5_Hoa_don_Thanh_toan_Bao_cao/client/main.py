import sys,requests
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QTabWidget,
 QTableWidget,QTableWidgetItem,QPushButton,QLabel,QMessageBox,QComboBox,QLineEdit,QFormLayout,
 QDoubleSpinBox,QDateEdit,QTextEdit,QHeaderView)
from PySide6.QtCore import Qt,QDate
from config import API_BASE_URL

class BillingWindow(QMainWindow):
 def __init__(self):
  super().__init__(); self.setWindowTitle("Quản lý hóa đơn – Thanh toán – Báo cáo"); self.resize(1150,740)
  self.tabs=QTabWidget(); self.setCentralWidget(self.tabs)
  self.invoice_ui(); self.payment_ui(); self.report_ui(); self.cash_ui(); self.refresh_all()
 def api(self,method,path,**kw):
  try:
   r=requests.request(method,API_BASE_URL+path,timeout=8,**kw); r.raise_for_status()
   return r.json() if r.content else {}
  except requests.RequestException as e:
   msg=str(e)
   try:
    detail=e.response.json().get("detail",msg)
    if isinstance(detail,list):
     msg="\n".join(
      f"{'.'.join(str(part) for part in item.get('loc', []))}: {item.get('msg', 'Dữ liệu không hợp lệ')}"
      for item in detail
     )
    else:
     msg=str(detail)
   except Exception: pass
   QMessageBox.critical(self,"Lỗi API",str(msg)); return None
 def table(self,headers):
  t=QTableWidget(0,len(headers)); t.setHorizontalHeaderLabels(headers)
  t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents); t.horizontalHeader().setStretchLastSection(True)
  t.setSelectionBehavior(QTableWidget.SelectRows); t.setEditTriggers(QTableWidget.NoEditTriggers); return t
 def fill(self,t,rows,keys):
  t.setRowCount(len(rows))
  for ri,row in enumerate(rows):
   for ci,key in enumerate(keys):
    it=QTableWidgetItem(str(row.get(key,""))); it.setTextAlignment(Qt.AlignCenter); t.setItem(ri,ci,it)
 def selected(self,t):
  r=t.currentRow()
  if r<0 or not t.item(r,0): QMessageBox.warning(self,"Chưa chọn","Chọn một dòng trong bảng trước."); return None
  return int(t.item(r,0).text())
 def invoice_ui(self):
  w=QWidget(); l=QVBoxLayout(w); l.addWidget(QLabel("<h2>Hóa đơn dịch vụ</h2>"))
  bar=QHBoxLayout(); self.orders_btn=QPushButton("Tải đơn đủ điều kiện"); self.make_btn=QPushButton("Lập hóa đơn từ đơn chọn"); self.inv_refresh=QPushButton("Làm mới")
  for b in [self.orders_btn,self.make_btn,self.inv_refresh]: bar.addWidget(b)
  l.addLayout(bar); l.addWidget(QLabel("Đơn đã hoàn thành và nghiệm thu:"))
  self.orders=self.table(["ID","Mã đơn","Khách hàng","Tổ chức","Tổng chi phí"]); l.addWidget(self.orders)
  l.addWidget(QLabel("Danh sách hóa đơn:"))
  self.invoices=self.table(["ID","Mã HĐ","Mã đơn","Khách hàng","Tổng tiền","Đã thu","Còn lại","Trạng thái"]); l.addWidget(self.invoices)
  self.orders_btn.clicked.connect(self.load_orders); self.make_btn.clicked.connect(self.make_invoice); self.inv_refresh.clicked.connect(self.load_invoices)
  self.tabs.addTab(w,"Hóa đơn")
  self.invoices.cellDoubleClicked.connect(self.use_invoice_for_payment)
 def payment_ui(self):
  w=QWidget(); l=QVBoxLayout(w); l.addWidget(QLabel("<h2>Ghi nhận và xác nhận thanh toán</h2>")); f=QFormLayout()
  self.invoice_id=QLineEdit(); self.invoice_id.setPlaceholderText("Nhập ID hóa đơn")
  self.amount=QDoubleSpinBox(); self.amount.setMaximum(1_000_000_000); self.amount.setDecimals(2); self.amount.setSuffix(" VNĐ")
  self.method=QComboBox(); self.method.addItem("Tiền mặt","CASH"); self.method.addItem("Chuyển khoản","BANK_TRANSFER")
  self.ref=QLineEdit(); self.ref.setPlaceholderText("Mã tham chiếu (bắt buộc với chuyển khoản)")
  self.staff=QLineEdit("Nhân viên thanh toán"); self.note=QLineEdit()
  for label,widget in [("ID hóa đơn",self.invoice_id),("Số tiền",self.amount),("Phương thức",self.method),("Mã tham chiếu",self.ref),("Người ghi nhận",self.staff),("Ghi chú",self.note)]: f.addRow(label,widget)
  l.addLayout(f); bar=QHBoxLayout()
  self.add_pay=QPushButton("Ghi nhận khoản thu – chờ xác nhận"); self.confirm=QPushButton("Xác nhận giao dịch đã kiểm tra"); self.fail=QPushButton("Đánh dấu thất bại")
  for b in [self.add_pay,self.confirm,self.fail]: bar.addWidget(b)
  l.addLayout(bar); self.payments=self.table(["ID","Mã giao dịch","ID HĐ","Số tiền","Phương thức","Trạng thái","Mã tham chiếu"]); l.addWidget(self.payments)
  self.add_pay.clicked.connect(self.create_payment); self.confirm.clicked.connect(self.confirm_payment); self.fail.clicked.connect(self.fail_payment)
  self.tabs.addTab(w,"Thanh toán")
 def report_ui(self):
  w=QWidget(); l=QVBoxLayout(w); l.addWidget(QLabel("<h2>Báo cáo doanh thu và công nợ</h2>")); bar=QHBoxLayout()
  self.dfrom=QDateEdit(QDate.currentDate().addMonths(-1)); self.dfrom.setCalendarPopup(True)
  self.dto=QDateEdit(QDate.currentDate()); self.dto.setCalendarPopup(True); self.report_btn=QPushButton("Xem báo cáo")
  for x in [QLabel("Từ ngày"),self.dfrom,QLabel("Đến ngày"),self.dto,self.report_btn]: bar.addWidget(x)
  l.addLayout(bar); self.report=QTextEdit(); self.report.setReadOnly(True); l.addWidget(self.report)
  l.addWidget(QLabel("Công nợ khách hàng tổ chức:")); self.debts=self.table(["Doanh nghiệp","Số hóa đơn","Tổng công nợ"]); l.addWidget(self.debts)
  self.report_btn.clicked.connect(self.load_report); self.tabs.addTab(w,"Báo cáo")
 def cash_ui(self):
  w=QWidget(); l=QVBoxLayout(w); l.addWidget(QLabel("<h2>Đối soát tiền mặt cuối ngày</h2>")); f=QFormLayout()
  self.cash_date=QDateEdit(QDate.currentDate()); self.cash_date.setCalendarPopup(True)
  self.actual=QDoubleSpinBox(); self.actual.setMaximum(1_000_000_000); self.actual.setDecimals(2); self.actual.setSuffix(" VNĐ")
  self.cash_note=QLineEdit(); f.addRow("Ngày đối soát",self.cash_date); f.addRow("Tiền thực tế bàn giao",self.actual); f.addRow("Ghi chú",self.cash_note)
  l.addLayout(f); self.reconcile_btn=QPushButton("Thực hiện đối soát"); l.addWidget(self.reconcile_btn)
  self.recons=self.table(["Ngày","Theo hệ thống","Thực tế","Chênh lệch","Kết quả","Ghi chú"]); l.addWidget(self.recons)
  self.reconcile_btn.clicked.connect(self.reconcile); self.tabs.addTab(w,"Đối soát")
 def refresh_all(self):
  self.load_orders(); self.load_invoices(); self.load_payments(); self.load_report(); self.load_recons()
 def load_orders(self):
  x=self.api("GET","/billing/eligible-orders")
  if x is not None:self.fill(self.orders,x,["id","order_code","customer_name","organization_name","total_amount"])
 def load_invoices(self):
  x=self.api("GET","/billing/invoices")
  if x is not None:self.fill(self.invoices,x,["id","invoice_code","order_code","customer_name","total_amount","paid_amount","remaining_amount","status"])
 def load_payments(self):
  x=self.api("GET","/billing/payments")
  if x is not None:self.fill(self.payments,x,["id","payment_code","invoice_id","amount","method","status","reference_no"])
 def make_invoice(self):
  oid=self.selected(self.orders)
  if oid is None:return
  x=self.api("POST","/billing/invoices",json={"service_order_id":oid})
  if x: QMessageBox.information(self,"Thành công",f"Đã lập hóa đơn {x['invoice_code']}"); self.load_orders(); self.load_invoices()
 def use_invoice_for_payment(self,row,column):
  item=self.invoices.item(row,0)
  remaining=self.invoices.item(row,6)
  if item and remaining:
   try:
    self.invoice_id.setText(item.text())
    self.amount.setValue(float(remaining.text()))
    self.tabs.setCurrentIndex(1)
   except ValueError:
    QMessageBox.warning(self,"Không đọc được số tiền","Không thể lấy số dư hóa đơn đã chọn.")
 def create_payment(self):
  try: iid=int(self.invoice_id.text())
  except ValueError: QMessageBox.warning(self,"Thiếu thông tin","Nhập ID hóa đơn hợp lệ."); return
  body={"amount":str(self.amount.value()),"method":self.method.currentData(),"reference_no":self.ref.text().strip() or None,
        "received_by":self.staff.text().strip() or "staff","note":self.note.text().strip() or None}
  x=self.api("POST",f"/billing/invoices/{iid}/payments",json=body)
  if x: QMessageBox.information(self,"Đã ghi nhận",f"Mã giao dịch {x['payment_code']} – đang chờ xác nhận"); self.load_payments()
 def confirm_payment(self):
  pid=self.selected(self.payments)
  if pid is None:return
  x=self.api("POST",f"/billing/payments/{pid}/confirm")
  if x: QMessageBox.information(self,"Đã xác nhận","Giao dịch đã xác nhận."); self.load_payments(); self.load_invoices(); self.load_report()
 def fail_payment(self):
  pid=self.selected(self.payments)
  if pid is None:return
  x=self.api("POST",f"/billing/payments/{pid}/fail",params={"reason":"Không xác minh được giao dịch"})
  if x: QMessageBox.information(self,"Đã cập nhật","Giao dịch được đánh dấu thất bại."); self.load_payments()
 def load_report(self):
  a=self.dfrom.date().toString("yyyy-MM-dd"); b=self.dto.date().toString("yyyy-MM-dd")
  x=self.api("GET","/billing/reports/summary",params={"from_date":a,"to_date":b})
  if x:
   self.report.setPlainText(
    f"BÁO CÁO {x['from_date']} – {x['to_date']}\n\nSố hóa đơn: {x['invoice_count']}\n"
    f"Giá trị hóa đơn lập trong kỳ: {float(x['invoice_value']):,.0f} VNĐ\n"
    f"Tiền mặt đã xác nhận: {float(x['cash_collected']):,.0f} VNĐ\n"
    f"Chuyển khoản đã xác nhận: {float(x['bank_collected']):,.0f} VNĐ\n"
    f"Tổng tiền đã thu: {float(x['total_collected']):,.0f} VNĐ\n"
    f"Công nợ còn lại hiện tại: {float(x['outstanding_debt']):,.0f} VNĐ\n\n"
    "Giao dịch PENDING/FAILED không được tính vào doanh thu đã thu.")
  d=self.api("GET","/billing/reports/debts")
  if d is not None:self.fill(self.debts,[{"organization_name":r["organization_name"],"invoice_count":r["invoice_count"],"total_debt":r["total_debt"]} for r in d],["organization_name","invoice_count","total_debt"])
 def reconcile(self):
  body={"reconciliation_date":self.cash_date.date().toString("yyyy-MM-dd"),"actual_amount":str(self.actual.value()),"note":self.cash_note.text() or None}
  x=self.api("POST","/billing/reconciliations/cash",json=body)
  if x: QMessageBox.information(self,"Đối soát",f"Kết quả: {x['status']} – chênh lệch {x['difference_amount']} VNĐ"); self.load_recons()
 def load_recons(self):
  x=self.api("GET","/billing/reconciliations/cash")
  if x is not None:self.fill(self.recons,x,["reconciliation_date","system_amount","actual_amount","difference_amount","status","note"])

if __name__=="__main__":
 app=QApplication(sys.argv); win=BillingWindow(); win.show(); sys.exit(app.exec())

# app.py
import sys
import os
import requests
import subprocess
import time
import logging
from urllib.parse import urlparse, parse_qs

# --- Import các thư viện cần thiết ---
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtCore import QUrl, QThread, pyqtSignal
import psutil # Thư viện mới để quản lý tiến trình

if sys.platform == "win32":
    import win32gui
    import win32con
    import win32process

# Cấu hình logging
log_dir = os.path.join(os.path.expanduser("~"), "MOS_Exams_Logs")
os.makedirs(log_dir, exist_ok=True)
logging.basicConfig(filename=os.path.join(log_dir, 'desktop_app.log'), level=logging.INFO, format='%(asctime)s - %(message)s')

# --- Lớp Worker để xử lý tác vụ nền ---
class ExamWorker(QThread):
    finished = pyqtSignal(int) # Tín hiệu bây giờ sẽ gửi đi Process ID (PID) của Excel

    def __init__(self, exam_data, parent=None):
        super().__init__(parent)
        self.exam_data = exam_data

    def run(self):
        try:
            download_url = self.exam_data['download_url']
            attempt_id = self.exam_data['attempt_id']
            
            exam_dir = os.path.join(os.path.expanduser("~"), "MOS_Exams")
            file_name = f"de-thi-{attempt_id}.xlsx"
            file_path = os.path.join(exam_dir, file_name)
            
            logging.info(f"Bắt đầu tải file từ: {download_url}")
            response = requests.get(download_url)
            response.raise_for_status()
            with open(file_path, 'wb') as f:
                f.write(response.content)
            logging.info(f"Tải file thành công về: {file_path}")

            os.startfile(file_path)
            logging.info("Đã gửi lệnh mở Excel.")
            
            time.sleep(5) # Chờ Excel khởi động

            # Tìm PID của tiến trình Excel vừa mở
            excel_pid = None
            file_name_no_ext = os.path.splitext(file_name)[0]
            # Lặp qua tất cả các tiến trình đang chạy
            for proc in psutil.process_iter(['pid', 'name']):
                if proc.info['name'].lower() == 'excel.exe':
                    try:
                        # Kiểm tra xem tiến trình này có đang mở file của chúng ta không
                        for item in proc.open_files():
                            if file_name_no_ext in item.path:
                                excel_pid = proc.info['pid']
                                break
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
                if excel_pid:
                    break
            
            if excel_pid:
                logging.info(f"Đã tìm thấy PID của Excel: {excel_pid}")
                self.finished.emit(excel_pid)
            else:
                logging.warning("Không tìm thấy PID của tiến trình Excel.")
                self.finished.emit(0) # Gửi 0 nếu thất bại

        except Exception as e:
            logging.error(f"Lỗi trong ExamWorker: {e}", exc_info=True)
            self.finished.emit(0)

# --- Lớp Cửa sổ chính của ứng dụng ---
class ExamWindow(QMainWindow):
    def __init__(self, exam_data):
        super().__init__()
        self.exam_data = exam_data
        self.setWindowTitle("MOS Exam Environment")
        self.showMaximized()

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)

        self.excel_container = QWidget()
        self.webview = QWebEngineView()
        
        question_url = self.exam_data.get("question_panel_url", "about:blank")
        self.webview.setUrl(QUrl(question_url))

        layout.addWidget(self.excel_container, 2)
        layout.addWidget(self.webview, 1)

        self.worker = ExamWorker(self.exam_data)
        self.worker.finished.connect(self.on_worker_finished)
        self.worker.start()

    def on_worker_finished(self, excel_pid):
        if excel_pid > 0:
            self.embed_excel(excel_pid)

    # --- THAY ĐỔI 2: Hàm embed_excel bây giờ nhận vào PID ---
    def embed_excel(self, excel_pid):
        try:
            logging.info(f"Bắt đầu tìm và nhúng cửa sổ Excel với PID: {excel_pid}...")
            
            hwnd_excel = None
            # Hàm callback để duyệt qua các cửa sổ và tìm cửa sổ có PID khớp
            def enum_windows_callback(hwnd, handles):
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                if pid == excel_pid and win32gui.IsWindowVisible(hwnd) and win32gui.GetParent(hwnd) == 0:
                    handles.append(hwnd)
            
            handles = []
            win32gui.EnumWindows(enum_windows_callback, handles)
            
            if handles:
                hwnd_excel = handles[0] # Lấy cửa sổ chính đầu tiên tìm được
                logging.info(f"Đã tìm thấy handle cửa sổ Excel: {hwnd_excel}")
                
                win32gui.SetParent(hwnd_excel, int(self.excel_container.winId()))
                
                style = win32gui.GetWindowLong(hwnd_excel, win32con.GWL_STYLE)
                style = style & ~win32con.WS_CAPTION & ~win32con.WS_THICKFRAME
                win32gui.SetWindowLong(hwnd_excel, win32con.GWL_STYLE, style)
                
                # --- THAY ĐỔI 3: Hiển thị lại cửa sổ Excel với trạng thái MAXIMIZED ---
                # Lệnh này sẽ buộc Excel phải vẽ lại và lấp đầy không gian container
                win32gui.ShowWindow(hwnd_excel, win32con.SW_MAXIMIZE)
                logging.info("Nhúng Excel thành công.")
            else:
                logging.warning(f"Không tìm thấy cửa sổ chính cho PID {excel_pid}.")
        except Exception as e:
            logging.error(f"Lỗi khi nhúng Excel: {e}", exc_info=True)


def main():
    app = QApplication(sys.argv)
    
    # Dữ liệu giả để test
    exam_data = {
        "download_url": "https://go.microsoft.com/fwlink/?LinkID=521962",
        "question_panel_url": "http://127.0.0.1:5500/2-test-webpage/index.html",
        "attempt_id": f"final-demo-{int(time.time())}"
    }

    window = ExamWindow(exam_data)
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()


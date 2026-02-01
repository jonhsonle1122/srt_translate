import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import re
from pathlib import Path
import threading
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


class SRTManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Quản lý file SRT")
        self.root.geometry("900x600")
        
        # Biến lưu đường dẫn folder
        self.folder_path = None
        
        # Danh sách file SRT (lưu đầy đủ thông tin)
        self.srt_files_data = []
        
        # Danh sách ngôn ngữ tìm thấy
        self.available_languages = set()
        
        # Biến cho trình duyệt
        self.driver = None
        self.upload_element_id = "upload-widget"
        
        # Biến để lặp qua các file
        self.current_file_index = 0
        self.selected_files_list = []
        
        # Biến cho ngôn ngữ dịch (mặc định tiếng Việt)
        self.target_language_var = tk.StringVar(value="Việt")
        
        # Lưu tên file gốc để đổi tên file download
        self.current_uploaded_filename = None
        
        # Lưu URL ban đầu để quay lại khi cần
        self.initial_url = None
        
        # Tạo giao diện
        self.create_widgets()
        
    def create_widgets(self):
        # Frame chứa nút chọn folder và dropdown ngôn ngữ (dùng grid để đường dẫn dài không đẩy nút)
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)
        top_frame.columnconfigure(1, weight=1, minsize=80)  # Cột đường dẫn folder: co giãn, không đẩy nút
        
        # Nút chọn folder
        self.btn_select_folder = ttk.Button(
            top_frame,
            text="Chọn folder chứa file SRT",
            command=self.select_folder
        )
        self.btn_select_folder.grid(row=0, column=0, padx=(0, 5), sticky=tk.W)
        
        # Label hiển thị đường dẫn folder (giới hạn độ rộng, rút gọn khi dài)
        self.label_folder = ttk.Label(
            top_frame,
            text="Chưa chọn folder",
            foreground="gray"
        )
        self.label_folder.grid(row=0, column=1, padx=5, sticky=tk.W)
        
        # Nút chọn tất cả file trong bảng
        self.btn_select_all = ttk.Button(
            top_frame,
            text="Chọn tất cả",
            command=self.select_all_files
        )
        self.btn_select_all.grid(row=0, column=2, padx=5, sticky=tk.W)
        
        # Nút bỏ chọn tất cả file trong bảng
        self.btn_deselect_all = ttk.Button(
            top_frame,
            text="Bỏ chọn tất cả",
            command=self.deselect_all_files
        )
        self.btn_deselect_all.grid(row=0, column=3, padx=5, sticky=tk.W)
        
        # Nút đổi tên file
        self.btn_rename_files = ttk.Button(
            top_frame,
            text="Đổi tên file",
            command=self.rename_selected_files
        )
        self.btn_rename_files.grid(row=0, column=4, padx=5, sticky=tk.W)
        
        # Dropdown ngôn ngữ
        lang_frame = ttk.Frame(top_frame)
        lang_frame.grid(row=0, column=5, padx=5, sticky=tk.E)
        
        ttk.Label(lang_frame, text="Lọc theo ngôn ngữ:").pack(side=tk.LEFT, padx=5)
        
        self.language_var = tk.StringVar(value="Tất cả")
        self.language_combo = ttk.Combobox(
            lang_frame,
            textvariable=self.language_var,
            values=["Tất cả"],
            state="readonly",
            width=12
        )
        self.language_combo.pack(side=tk.LEFT, padx=5)
        self.language_combo.bind("<<ComboboxSelected>>", self.on_language_change)
        
        # Frame chứa ô nhập URL và nút Mở trang (dùng grid để ô URL không đẩy mất nút)
        url_frame = ttk.Frame(self.root, padding="10")
        url_frame.pack(fill=tk.X)
        url_frame.columnconfigure(1, weight=1, minsize=100)  # Cột ô URL: co giãn nhưng không đẩy nút
        
        ttk.Label(url_frame, text="URL trang web:").grid(row=0, column=0, padx=(0, 5), sticky=tk.W)
        
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(url_frame, textvariable=self.url_var, width=40)
        self.url_entry.grid(row=0, column=1, padx=5, sticky=tk.EW)
        self.url_entry.insert(0, "https://translatesubtitles.co/")
        
        # Dropdown chọn ngôn ngữ dịch
        ttk.Label(url_frame, text="Ngôn ngữ dịch:").grid(row=0, column=2, padx=(10, 5), sticky=tk.W)
        
        # Danh sách ngôn ngữ phổ biến
        target_languages = ["Việt", "English", "中文", "日本語", "한국어", "Français", "Deutsch", "Español", "Português", "Русский"]
        self.target_language_combo = ttk.Combobox(
            url_frame,
            textvariable=self.target_language_var,
            values=target_languages,
            state="readonly",
            width=12
        )
        self.target_language_combo.grid(row=0, column=3, padx=5, sticky=tk.W)
        
        self.btn_open_page = ttk.Button(
            url_frame,
            text="Mở trang",
            command=self.open_translate_page
        )
        self.btn_open_page.grid(row=0, column=4, padx=5, sticky=tk.W)
        
        # Nút đóng trình duyệt
        self.btn_close_browser = ttk.Button(
            url_frame,
            text="Đóng trình duyệt",
            command=self.close_browser
        )
        self.btn_close_browser.grid(row=0, column=5, padx=5, sticky=tk.W)
        
        # Frame chứa bảng danh sách file
        table_frame = ttk.Frame(self.root, padding="10")
        table_frame.pack(fill=tk.BOTH, expand=True)
        
        # Tạo bảng với Treeview (thêm cột chọn và trạng thái xử lý)
        columns = ("Chọn", "Tên file", "Trạng thái", "Trạng thái xử lý", "Mô tả", "Ngôn ngữ")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        
        # Định nghĩa tiêu đề và độ rộng cột
        self.tree.heading("Chọn", text="Chọn")
        self.tree.heading("Tên file", text="Tên file")
        self.tree.heading("Trạng thái", text="Trạng thái")
        self.tree.heading("Trạng thái xử lý", text="Trạng thái xử lý")
        self.tree.heading("Mô tả", text="Mô tả")
        self.tree.heading("Ngôn ngữ", text="Ngôn ngữ")
        
        self.tree.column("Chọn", width=50, anchor=tk.CENTER)
        self.tree.column("Tên file", width=200, anchor=tk.W)
        self.tree.column("Trạng thái", width=120, anchor=tk.CENTER)
        self.tree.column("Trạng thái xử lý", width=150, anchor=tk.CENTER)
        self.tree.column("Mô tả", width=200, anchor=tk.W)
        self.tree.column("Ngôn ngữ", width=100, anchor=tk.CENTER)
        
        # Scrollbar cho bảng
        scrollbar_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        # Đặt vị trí các widget
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        # Bind click để chọn/bỏ chọn file
        self.tree.bind("<Button-1>", self.on_tree_click)
        
    def detect_language_from_filename(self, filename):
        """
        Phát hiện ngôn ngữ từ tên file dựa trên đuôi như _vi, _en, etc.
        Nếu không tìm thấy, trả về 'en' mặc định
        """
        # Loại bỏ phần mở rộng .srt
        name_without_ext = Path(filename).stem
        
        # Tìm pattern _xx ở cuối tên file (xx là mã ngôn ngữ 2 ký tự)
        pattern = r'_([a-z]{2})$'
        match = re.search(pattern, name_without_ext, re.IGNORECASE)
        
        if match:
            lang_code = match.group(1).lower()
            return lang_code
        
        # Mặc định là 'en' nếu không tìm thấy
        return "en"
    
    def get_file_status(self, filepath):
        """Lấy trạng thái của file"""
        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            if size > 0:
                return "Sẵn sàng"
            else:
                return "File trống"
        return "Không tồn tại"
    
    def get_file_description(self, filepath):
        """Lấy mô tả của file"""
        try:
            size = os.path.getsize(filepath)
            size_kb = size / 1024
            return f"Kích thước: {size_kb:.2f} KB"
        except:
            return "Không thể đọc"
    
    def select_folder(self):
        """Mở dialog chọn folder"""
        folder = filedialog.askdirectory(title="Chọn folder chứa file SRT")
        
        if folder:
            self.folder_path = folder
            # Rút gọn tên folder khi hiển thị để không đẩy mất nút (tối đa 45 ký tự)
            display_name = os.path.basename(folder)
            max_len = 45
            if len(display_name) > max_len:
                display_name = display_name[: max_len - 3] + "..."
            self.label_folder.config(text=f"Folder: {display_name}", foreground="black")
            self.load_srt_files()
    
    def load_srt_files(self):
        """Load danh sách file SRT từ folder đã chọn"""
        if not self.folder_path:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn folder trước!")
            return
        
        # Reset dữ liệu
        self.srt_files_data = []
        self.available_languages = set()
        
        # Reset danh sách file đã chọn và index khi chọn folder mới
        self.selected_files_list = []
        self.current_file_index = 0
        self.current_uploaded_filename = None
        
        # Tìm tất cả file .srt trong folder
        try:
            for file in os.listdir(self.folder_path):
                if file.lower().endswith('.srt'):
                    filepath = os.path.join(self.folder_path, file)
                    
                    # Phát hiện ngôn ngữ từ tên file
                    detected_lang = self.detect_language_from_filename(file)
                    
                    # Thêm ngôn ngữ vào danh sách
                    self.available_languages.add(detected_lang)
                    
                    # Lấy thông tin file
                    status = self.get_file_status(filepath)
                    description = self.get_file_description(filepath)
                    
                    # Lưu dữ liệu file
                    self.srt_files_data.append({
                        'filename': file,
                        'filepath': filepath,
                        'status': status,
                        'description': description,
                        'language': detected_lang,
                        'selected': False,  # Mặc định không chọn
                        'processing_status': "Chưa xử lý"  # Trạng thái xử lý
                    })
            
            # Cập nhật dropdown với danh sách ngôn ngữ tìm thấy
            self.update_language_dropdown()
            
            # Hiển thị file (theo bộ lọc hiện tại)
            self.filter_and_display_files()
            
            if not self.srt_files_data:
                messagebox.showinfo("Thông báo", "Không tìm thấy file SRT nào trong folder này!")
            else:
                messagebox.showinfo("Thành công", f"Đã tải {len(self.srt_files_data)} file SRT!")
            # Cập nhật nút Mở trang / Tiếp tục (chọn folder mới, file chưa xử lý → vẫn "Tiếp tục" nếu trình duyệt đang mở)
            self.update_open_button_text()
                
        except Exception as e:
            messagebox.showerror("Lỗi", f"Không thể đọc folder:\n{str(e)}")
    
    def update_language_dropdown(self):
        """Cập nhật dropdown với danh sách ngôn ngữ tìm thấy"""
        # Sắp xếp danh sách ngôn ngữ
        sorted_languages = sorted(self.available_languages)
        
        # Tạo danh sách với "Tất cả" ở đầu
        language_list = ["Tất cả"] + sorted_languages
        
        # Cập nhật giá trị dropdown
        self.language_combo['values'] = language_list
        
        # Đặt mặc định là "Tất cả"
        self.language_var.set("Tất cả")
    
    def filter_and_display_files(self):
        """Lọc và hiển thị file theo ngôn ngữ được chọn"""
        # Xóa dữ liệu cũ trong bảng
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Lấy ngôn ngữ được chọn
        selected_lang = self.language_var.get()
        
        # Lọc file
        if selected_lang == "Tất cả":
            filtered_files = self.srt_files_data
        else:
            filtered_files = [f for f in self.srt_files_data if f['language'] == selected_lang]
        
        # Hiển thị file đã lọc
        for file_data in filtered_files:
            selected_text = "✓" if file_data.get('selected', False) else ""
            processing_status = file_data.get('processing_status', 'Chưa xử lý')
            self.tree.insert(
                "",
                tk.END,
                values=(
                    selected_text,
                    file_data['filename'],
                    file_data['status'],
                    processing_status,
                    file_data['description'],
                    file_data['language']
                ),
                tags=(file_data['filepath'],)  # Lưu filepath trong tags
            )
    
    def on_language_change(self, event=None):
        """Xử lý khi thay đổi ngôn ngữ trong dropdown - lọc file theo ngôn ngữ"""
        self.filter_and_display_files()
    
    def select_all_files(self):
        """Chọn tất cả các file trong danh sách hiện tại"""
        try:
            # Đặt selected = True cho tất cả file đang hiển thị (theo bộ lọc ngôn ngữ hiện tại)
            current_lang = self.language_var.get()
            for file_data in self.srt_files_data:
                if current_lang == "Tất cả" or file_data['language'] == current_lang:
                    file_data['selected'] = True
            # Cập nhật lại bảng hiển thị
            self.filter_and_display_files()
        except Exception as e:
            print(f"Lỗi khi chọn tất cả file: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Lỗi", f"Không thể chọn tất cả file:\n{str(e)}")
    
    def deselect_all_files(self):
        """Bỏ chọn tất cả các file trong danh sách hiện tại"""
        try:
            # Đặt selected = False cho tất cả file đang hiển thị (theo bộ lọc ngôn ngữ hiện tại)
            current_lang = self.language_var.get()
            for file_data in self.srt_files_data:
                if current_lang == "Tất cả" or file_data['language'] == current_lang:
                    file_data['selected'] = False
            # Cập nhật lại bảng hiển thị
            self.filter_and_display_files()
        except Exception as e:
            print(f"Lỗi khi bỏ chọn tất cả file: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("Lỗi", f"Không thể bỏ chọn tất cả file:\n{str(e)}")
    
    def rename_selected_files(self):
        """Đổi tên các file được chọn từ máy tính với đuôi ngôn ngữ đã chọn"""
        # Mở dialog chọn nhiều file từ máy tính
        filepaths = filedialog.askopenfilenames(
            title="Chọn các file SRT cần đổi tên",
            filetypes=[("SRT files", "*.srt"), ("All files", "*.*")]
        )
        
        if not filepaths:
            return
        
        # Lấy mã ngôn ngữ từ dropdown ngôn ngữ dịch
        lang_code = self.get_language_code()
        target_lang = self.target_language_var.get()
        
        # Xác nhận với người dùng
        confirm = messagebox.askyesno(
            "Xác nhận",
            f"Bạn có muốn đổi tên {len(filepaths)} file đã chọn với đuôi '{target_lang}' ({lang_code})?\n\n"
            f"- File không có đuôi: sẽ thêm _{lang_code}\n"
            f"- File đã có đuôi: sẽ thay thế bằng _{lang_code}"
        )
        
        if not confirm:
            return
        
        # Đếm số file đổi tên thành công/thất bại
        success_count = 0
        error_count = 0
        renamed_files = []
        
        for old_filepath in filepaths:
            try:
                if not os.path.exists(old_filepath):
                    error_count += 1
                    print(f"File không tồn tại: {old_filepath}")
                    continue
                
                old_filename = os.path.basename(old_filepath)
                
                # Lấy thư mục chứa file
                file_dir = os.path.dirname(old_filepath)
                
                # Lấy tên file không có extension
                name_without_ext = Path(old_filename).stem
                extension = Path(old_filename).suffix
                
                # Loại bỏ đuôi ngôn ngữ cũ nếu có (pattern _xx ở cuối)
                pattern = r'_([a-z]{2})$'
                name_without_ext = re.sub(pattern, '', name_without_ext, flags=re.IGNORECASE)
                
                # Tạo tên file mới với đuôi ngôn ngữ mới
                new_name = f"{name_without_ext}_{lang_code}{extension}"
                new_filepath = os.path.join(file_dir, new_name)
                
                # Kiểm tra xem file mới đã tồn tại chưa
                if os.path.exists(new_filepath) and new_filepath != old_filepath:
                    # Nếu file đã tồn tại, thêm số vào cuối
                    counter = 1
                    while os.path.exists(new_filepath):
                        new_name = f"{name_without_ext}_{lang_code}_{counter}{extension}"
                        new_filepath = os.path.join(file_dir, new_name)
                        counter += 1
                
                # Đổi tên file trên disk
                if old_filepath != new_filepath:
                    os.rename(old_filepath, new_filepath)
                    renamed_files.append((old_filename, new_name))
                    success_count += 1
                    print(f"Đã đổi tên: {old_filename} -> {new_name}")
                else:
                    print(f"File đã có tên đúng: {old_filename}")
                    success_count += 1
                    
            except Exception as e:
                error_count += 1
                print(f"Lỗi khi đổi tên file {old_filepath}: {e}")
                import traceback
                traceback.print_exc()
        
        # Nếu đang có folder được chọn, reload lại danh sách file
        if self.folder_path:
            self.load_srt_files()
        
        # Hiển thị kết quả
        if success_count > 0:
            result_msg = f"Đã đổi tên thành công {success_count} file!"
            if error_count > 0:
                result_msg += f"\nLỗi: {error_count} file"
            
            # Hiển thị danh sách file đã đổi tên nếu có
            if renamed_files:
                details = "\n\nCác file đã đổi tên:\n"
                for old_name, new_name in renamed_files[:10]:  # Chỉ hiển thị 10 file đầu
                    details += f"  • {old_name} → {new_name}\n"
                if len(renamed_files) > 10:
                    details += f"  ... và {len(renamed_files) - 10} file khác"
                result_msg += details
            
            messagebox.showinfo("Thành công", result_msg)
        else:
            messagebox.showerror("Lỗi", f"Không thể đổi tên file nào!\nLỗi: {error_count} file")
    
    def update_file_status_in_tree(self, file_data):
        """Cập nhật trạng thái xử lý của file trong bảng"""
        # Tìm item trong tree có filepath tương ứng
        for item in self.tree.get_children():
            tags = self.tree.item(item, "tags")
            if tags and tags[0] == file_data['filepath']:
                # Cập nhật giá trị cột "Trạng thái xử lý" (cột thứ 4, index 3)
                values = list(self.tree.item(item, "values"))
                if len(values) >= 4:
                    values[3] = file_data.get('processing_status', 'Chưa xử lý')
                    self.tree.item(item, values=values)
                break
    
    def on_tree_click(self, event):
        """Xử lý khi click vào bảng để chọn/bỏ chọn file"""
        region = self.tree.identify_region(event.x, event.y)
        if region == "cell":
            # Sửa lại cho Python 3.13 - identify_column chỉ nhận 1 tham số
            column = self.tree.identify_column(event.x)
            item = self.tree.identify_row(event.y)
            
            # Nếu click vào cột "Chọn"
            if column == "#1":
                # Lấy filepath từ tags
                tags = self.tree.item(item, "tags")
                if tags:
                    filepath = tags[0]
                    # Tìm file trong dữ liệu
                    for file_data in self.srt_files_data:
                        if file_data['filepath'] == filepath:
                            # Đảo trạng thái chọn
                            file_data['selected'] = not file_data.get('selected', False)
                            # Cập nhật hiển thị
                            selected_text = "✓" if file_data['selected'] else ""
                            self.tree.set(item, "Chọn", selected_text)
                            break
    
    def is_driver_alive(self):
        """Kiểm tra xem driver còn hoạt động không"""
        if not self.driver:
            return False
        try:
            # Thử lấy current_url để kiểm tra session
            _ = self.driver.current_url
            return True
        except:
            return False
    
    def close_browser(self):
        """Đóng trình duyệt nếu đang mở"""
        if not self.driver:
            messagebox.showinfo("Thông báo", "Không có trình duyệt nào đang mở.")
            return
        
        if not self.is_driver_alive():
            messagebox.showinfo("Thông báo", "Trình duyệt đã được đóng.")
            self.driver = None
            # Reset các biến khi trình duyệt đã đóng
            self.current_file_index = 0
            self.selected_files_list = []
            self.current_uploaded_filename = None
            self.initial_url = None
            self.update_open_button_text()
            return
        
        try:
            # Xác nhận trước khi đóng
            confirm = messagebox.askyesno(
                "Xác nhận",
                "Bạn có chắc chắn muốn đóng trình duyệt?\n\nLưu ý: Quá trình xử lý file đang chạy sẽ bị dừng."
            )
            
            if confirm:
                self.driver.quit()
                self.driver = None
                # Reset các biến khi đóng trình duyệt
                self.current_file_index = 0
                self.selected_files_list = []
                self.current_uploaded_filename = None
                self.initial_url = None
                messagebox.showinfo("Thành công", "Đã đóng trình duyệt.")
                self.update_open_button_text()
        except Exception as e:
            print(f"Lỗi khi đóng trình duyệt: {e}")
            self.driver = None
            # Reset các biến khi có lỗi đóng trình duyệt
            self.current_file_index = 0
            self.selected_files_list = []
            self.current_uploaded_filename = None
            self.initial_url = None
            messagebox.showerror("Lỗi", f"Không thể đóng trình duyệt:\n{str(e)}")
            self.update_open_button_text()
    
    def update_open_button_text(self):
        """Cập nhật chữ nút: 'Tiếp tục' khi đã mở trang và còn file lỗi hoặc file chưa xử lý"""
        try:
            has_error = any(f.get('processing_status') == 'Lỗi' for f in self.srt_files_data)
            has_pending = any(f.get('processing_status') == 'Chưa xử lý' for f in self.srt_files_data)
            if self.driver and self.is_driver_alive() and (has_error or has_pending):
                self.btn_open_page.config(text="Tiếp tục")
            else:
                self.btn_open_page.config(text="Mở trang")
        except Exception:
            self.btn_open_page.config(text="Mở trang")
    
    def open_translate_page(self):
        """Mở trang web và tự động upload file, hoặc Tiếp tục xử lý các file lỗi"""
        url = self.url_var.get().strip()
        if not url or url == "https://":
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập URL hợp lệ!")
            return
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # Trình duyệt đã mở → nhấn "Tiếp tục": xử lý file lỗi trước, không có thì xử lý file chưa xử lý
        if self.driver and self.is_driver_alive():
            error_files = [f for f in self.srt_files_data if f.get('processing_status') == 'Lỗi']
            pending_files = [f for f in self.srt_files_data if f.get('processing_status') == 'Chưa xử lý' and f.get('selected', False)]
            if error_files:
                self.selected_files_list = list(error_files)
                self.current_file_index = 0
                self.current_uploaded_filename = None
                for f in self.selected_files_list:
                    f['processing_status'] = "Chưa xử lý"
                    self.update_file_status_in_tree(f)
                self.root.after(500, self.auto_upload_file)
                return
            if pending_files:
                self.selected_files_list = list(pending_files)
                self.current_file_index = 0
                self.current_uploaded_filename = None
                self.root.after(500, self.auto_upload_file)
                return
            messagebox.showwarning(
                "Cảnh báo",
                "Trình duyệt đã được mở!\n\nKhông còn file lỗi hoặc file chưa xử lý để tiếp tục.\nSử dụng nút 'Đóng trình duyệt' nếu muốn mở trang mới."
            )
            return
        
        # Chưa mở trình duyệt: mở trang mới
        self.current_file_index = 0
        self.selected_files_list = []
        self.current_uploaded_filename = None
        
        thread = threading.Thread(target=self._open_browser, args=(url,), daemon=True)
        thread.start()
    
    def _open_browser(self, url):
        """Mở trình duyệt trong thread riêng"""
        try:
            # Cấu hình Chrome options
            chrome_options = Options()
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Tạo driver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # Lưu URL ban đầu
            self.initial_url = url
            
            # Mở URL
            self.driver.get(url)
            
            # Ẩn dấu hiệu automation
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            # Tự động tìm và upload file
            self.root.after(500, self.auto_upload_file)
            
        except Exception as e:
            error_msg = f"Lỗi khi mở trình duyệt:\n{str(e)}\n\nVui lòng đảm bảo đã cài đặt Chrome và ChromeDriver."
            self.root.after(0, lambda: messagebox.showerror("Lỗi", error_msg))
    
    def auto_upload_file(self):
        """Tự động tìm ô chọn file, upload file và chờ element goog-te-combo"""
        if not self.driver or not self.is_driver_alive():
            return
        
        try:
            # Chỉ lấy lại danh sách file nếu chưa có (khi mở trang mới)
            # Nếu đang xử lý file tiếp theo thì giữ nguyên danh sách và index
            if not self.selected_files_list:
                # Lấy danh sách file đã chọn từ srt_files_data hiện tại
                self.selected_files_list = [f for f in self.srt_files_data if f.get('selected', False)]
                self.current_file_index = 0
                # Reset trạng thái xử lý cho tất cả file
                for f in self.selected_files_list:
                    f['processing_status'] = "Chưa xử lý"
            
            if not self.selected_files_list:
                print("Không có file nào được chọn")
                return
            
            # Kiểm tra xem còn file nào không
            if self.current_file_index >= len(self.selected_files_list):
                print("Đã xử lý xong tất cả các file!")
                return
            
            # Lấy file hiện tại
            file_data = self.selected_files_list[self.current_file_index]
            filepath = file_data['filepath']
            
            # Lưu tên file gốc để đổi tên file download sau này
            self.current_uploaded_filename = file_data['filename']
            
            # Cập nhật trạng thái xử lý
            file_data['processing_status'] = "Đang xử lý..."
            self.update_file_status_in_tree(file_data)
            
            print(f"\n=== Xử lý file {self.current_file_index + 1}/{len(self.selected_files_list)}: {file_data['filename']} ===")
            
            print(f"Bắt đầu upload file: {file_data['filename']}")
            
            # Sử dụng code như người dùng yêu cầu
            timeout = 2
            wait = WebDriverWait(self.driver, timeout)
            
            # Tìm form với ID upload-widget
            print("Đang tìm form upload-widget...")
            form = wait.until(
                EC.presence_of_element_located((By.ID, "upload-widget"))
            )
            print("Đã tìm thấy form upload-widget!")
            
            # Thử click vào form để kích hoạt input file (nếu cần)
            # try:
            #     form.click()
            #     import time
            #     time.sleep(0.5)  # Đợi input file được tạo
            # except:
            #     pass
            
            # Tìm input type=file - thử nhiều cách
            print("Đang tìm input file...")
            file_input = None
            
            # Cách 1: Tìm trong upload-widget
            try:
                file_input = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#upload-widget input[type='file']"))
                )
                print("Đã tìm thấy input file (trong upload-widget)!")
            except:
                # Cách 2: Tìm input file trong form
                try:
                    file_input = form.find_element(By.CSS_SELECTOR, "input[type='file']")
                    print("Đã tìm thấy input file (trong form)!")
                except:
                    # Cách 3: Tìm input file trong toàn bộ trang
                    try:
                        file_input = wait.until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']"))
                        )
                        print("Đã tìm thấy input file (trong trang)!")
                    except:
                        # Cách 4: Tìm bằng xpath
                        try:
                            file_input = wait.until(
                                EC.presence_of_element_located((By.XPATH, "//input[@type='file']"))
                            )
                            print("Đã tìm thấy input file (bằng xpath)!")
                        except Exception as e:
                            print(f"Không tìm thấy input file: {e}")
                            raise
            
            if file_input:
                # Upload file
                file_input.send_keys(filepath)
                print(f"Đã upload file: {file_data['filename']}")
            else:
                raise Exception("Không thể tìm thấy input file")
            
            # Chờ element goog-te-combo xuất hiện
            self.root.after(500, self.wait_for_goog_te_combo)
            
        except Exception as e:
            print(f"Lỗi khi tự động upload file: {e}")
            import traceback
            traceback.print_exc()
            # Chuyển sang file tiếp theo nếu có lỗi
            self.current_file_index += 1
            if self.current_file_index < len(self.selected_files_list):
                self.root.after(1000, self.process_next_file)
            else:
                print("\n=== Đã xử lý xong tất cả các file! ===")
                # Hiển thị thông báo hoàn thành
                total_files = len(self.selected_files_list)
                success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
            
        except Exception as e:
            print(f"Lỗi khi tự động upload file: {e}")
            import traceback
            traceback.print_exc()
            # Vẫn chờ goog-te-combo
            self.root.after(500, self.wait_for_goog_te_combo)
    
    def wait_for_goog_te_combo(self, retry_after_refresh=False):
        """Chờ element với class goog-te-combo xuất hiện và chọn tiếng Việt"""
        if not self.driver or not self.is_driver_alive():
            return
        
        try:
            print("Đang chờ element goog-te-combo...")
            wait = WebDriverWait(self.driver, 8)  # Giảm thời gian chờ xuống 8 giây
            
            # Thử nhiều cách tìm element
            goog_te_combo = None
            try:
                goog_te_combo = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".goog-te-combo"))
                )
                print("Đã tìm thấy element goog-te-combo!")
            except:
                try:
                    goog_te_combo = wait.until(
                        EC.presence_of_element_located((By.CLASS_NAME, "goog-te-combo"))
                    )
                    print("Đã tìm thấy element goog-te-combo (bằng CLASS_NAME)!")
                except:
                    try:
                        goog_te_combo = wait.until(
                            EC.presence_of_element_located((By.XPATH, "//select[@class='goog-te-combo']"))
                        )
                        print("Đã tìm thấy element goog-te-combo (bằng XPATH)!")
                    except Exception as e:
                        print(f"Không tìm thấy element goog-te-combo (có thể chưa load): {e}")
                        
                        # Nếu chưa refresh lần nào, thử refresh trang (F5)
                        if not retry_after_refresh:
                            print("Không tìm thấy element lần đầu, đang refresh trang (F5)...")
                            try:
                                if self.driver and self.is_driver_alive():
                                    current_url = self.driver.current_url
                                    self.driver.refresh()  # Refresh trang
                                    import time
                                    time.sleep(2)  # Chờ trang load lại
                                    print("Đã refresh trang, thử lại tìm element...")
                                    # Thử lại sau khi refresh
                                    self.root.after(2000, lambda: self.wait_for_goog_te_combo(retry_after_refresh=True))
                                    return
                            except Exception as refresh_error:
                                print(f"Lỗi khi refresh trang: {refresh_error}")
                                # Nếu refresh lỗi, tiếp tục đánh dấu lỗi
                        
                        # Nếu đã refresh rồi mà vẫn không tìm thấy, đánh dấu lỗi
                        print("Đã refresh nhưng vẫn không tìm thấy element, đánh dấu lỗi...")
                        # Đánh dấu lỗi cho file hiện tại
                        if self.current_file_index < len(self.selected_files_list):
                            file_data = self.selected_files_list[self.current_file_index]
                            file_data['processing_status'] = "Lỗi"
                            self.update_file_status_in_tree(file_data)
                            print(f"Đã đánh dấu file {file_data['filename']} là Lỗi (không tìm thấy select)")
                        
                        # Quay về trang ban đầu nếu có
                        if self.initial_url and self.driver and self.is_driver_alive():
                            try:
                                print(f"Đang quay về trang ban đầu: {self.initial_url}")
                                self.driver.get(self.initial_url)
                                import time
                                time.sleep(1)
                                print("Đã quay về trang ban đầu")
                            except Exception as e2:
                                print(f"Lỗi khi quay về trang ban đầu: {e2}")
                        
                        # Chuyển sang file tiếp theo
                        self.current_file_index += 1
                        if self.current_file_index < len(self.selected_files_list):
                            print("Chuyển sang file tiếp theo (không tìm thấy select)...")
                            self.root.after(2000, self.process_next_file)
                        else:
                            print("\n=== Đã xử lý xong tất cả các file! ===")
                            # Hiển thị thông báo hoàn thành
                            total_files = len(self.selected_files_list)
                            success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                            error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                            message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                            self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
                        return
            
            if goog_te_combo:
                # Đợi element có thể click được
                print("Đang đợi element goog-te-combo có thể click được...")
                try:
                    goog_te_combo = wait.until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, ".goog-te-combo"))
                    )
                except:
                    try:
                        goog_te_combo = wait.until(
                            EC.element_to_be_clickable((By.CLASS_NAME, "goog-te-combo"))
                        )
                    except:
                        pass
                
                # Chờ dropdown có options/giá trị trước khi chọn
                print("Đang chờ dropdown có giá trị...")
                import time
                max_wait_options = 10  # Chờ tối đa 10 giây để dropdown có options
                options_ready = False
                
                for i in range(max_wait_options * 2):  # Kiểm tra mỗi 0.5 giây
                    try:
                        from selenium.webdriver.support.ui import Select
                        select = Select(goog_te_combo)
                        options = select.options
                        
                        # Kiểm tra xem có options và có giá trị không rỗng không
                        if len(options) > 1:  # Có ít nhất 1 option (không tính option đầu tiên nếu là placeholder)
                            # Kiểm tra xem có option có text không rỗng không
                            has_valid_option = False
                            for opt in options:
                                if opt.text and opt.text.strip() and opt.get_attribute("value"):
                                    has_valid_option = True
                                    break
                            
                            if has_valid_option:
                                print(f"Đã tìm thấy {len(options)} options trong dropdown")
                                options_ready = True
                                break
                    except Exception as e:
                        pass
                    
                    time.sleep(0.5)
                
                if not options_ready:
                    print("Cảnh báo: Dropdown chưa có giá trị sau khi chờ, vẫn thử tiếp tục...")
                
                # Scroll đến element để đảm bảo nó hiển thị
                print("Đang scroll đến element...")
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", goog_te_combo)
                time.sleep(0.3)
                
                # Chọn ngôn ngữ từ dropdown (mặc định "Việt")
                target_lang = self.target_language_var.get()
                print(f"Đang chọn ngôn ngữ: {target_lang}")
                
                # Thử nhiều cách để chọn
                selection_success = False
                try:
                    # Cách 1: Sử dụng Select class
                    from selenium.webdriver.support.ui import Select
                    select = Select(goog_te_combo)
                    
                    # Kiểm tra lại options trước khi chọn
                    options = select.options
                    if len(options) == 0:
                        print("Dropdown chưa có options, đợi thêm...")
                        time.sleep(2)
                        options = select.options
                    
                    if len(options) > 0:
                        # Thử chọn theo text từ dropdown
                        try:
                            select.select_by_visible_text(target_lang)
                            print(f"Đã chọn ngôn ngữ: {target_lang} (bằng visible_text)")
                            selection_success = True
                        except:
                            # Thử tìm option có text chứa target_lang
                            found = False
                            for option in options:
                                option_text = option.text.lower() if option.text else ""
                                target_lang_lower = target_lang.lower()
                                
                                # Kiểm tra nhiều điều kiện
                                if (option_text and 
                                    (target_lang_lower in option_text or 
                                     option_text in target_lang_lower or
                                     (target_lang == "Việt" and ("việt" in option_text or "vietnamese" in option_text or option.get_attribute("value") == "vi")) or
                                     (target_lang == "English" and ("english" in option_text or "en" in option.get_attribute("value", "").lower() if option.get_attribute("value") else False)))):
                                    select.select_by_visible_text(option.text)
                                    print(f"Đã chọn ngôn ngữ: {option.text}")
                                    found = True
                                    selection_success = True
                                    break
                            
                            if not found:
                                # Thử chọn bằng value nếu target_lang là mã ngôn ngữ ngắn
                                lang_codes = {
                                    "Việt": "vi",
                                    "English": "en",
                                    "中文": "zh",
                                    "日本語": "ja",
                                    "한국어": "ko",
                                    "Français": "fr",
                                    "Deutsch": "de",
                                    "Español": "es",
                                    "Português": "pt",
                                    "Русский": "ru"
                                }
                                if target_lang in lang_codes:
                                    try:
                                        select.select_by_value(lang_codes[target_lang])
                                        print(f"Đã chọn ngôn ngữ: {target_lang} (bằng value: {lang_codes[target_lang]})")
                                        selection_success = True
                                    except:
                                        print(f"Không thể chọn ngôn ngữ: {target_lang} bằng value")
                    else:
                        print("Dropdown vẫn chưa có options, không thể chọn")
                        # Đánh dấu lỗi và chuyển file tiếp theo
                        if self.current_file_index < len(self.selected_files_list):
                            file_data = self.selected_files_list[self.current_file_index]
                            file_data['processing_status'] = "Lỗi"
                            self.update_file_status_in_tree(file_data)
                            print(f"Đã đánh dấu file {file_data['filename']} là Lỗi (dropdown không có options)")
                        
                        # Quay về trang ban đầu nếu có
                        if self.initial_url and self.driver and self.is_driver_alive():
                            try:
                                print(f"Đang quay về trang ban đầu: {self.initial_url}")
                                self.driver.get(self.initial_url)
                                import time
                                time.sleep(1)
                                print("Đã quay về trang ban đầu")
                            except Exception as e2:
                                print(f"Lỗi khi quay về trang ban đầu: {e2}")
                        
                        # Chuyển sang file tiếp theo
                        self.current_file_index += 1
                        if self.current_file_index < len(self.selected_files_list):
                            print("Chuyển sang file tiếp theo...")
                            self.root.after(2000, self.process_next_file)
                        else:
                            print("\n=== Đã xử lý xong tất cả các file! ===")
                            # Hiển thị thông báo hoàn thành
                            total_files = len(self.selected_files_list)
                            success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                            error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                            message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                            self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
                        
                except Exception as e:
                    print(f"Lỗi khi chọn option: {e}")
                    # Thử cách khác: tìm option trực tiếp
                    try:
                        # Tìm option có text chứa target_lang
                        option = goog_te_combo.find_element(By.XPATH, f".//option[contains(text(), '{target_lang}')]")
                        option.click()
                        print(f"Đã chọn ngôn ngữ: {target_lang} (bằng tìm option trực tiếp)")
                        selection_success = True
                    except:
                        print(f"Không thể chọn ngôn ngữ: {target_lang}, có thể option không tồn tại")
                
                # Sau khi chọn xong, kiểm tra thẻ tr xuất hiện
                if selection_success:
                    print("Đã chọn ngôn ngữ thành công, kiểm tra thẻ tr...")
                    self.root.after(500, self.check_tr_element)
                else:
                    print("Không thể chọn ngôn ngữ, bỏ qua file này và chuyển sang file tiếp theo...")
                    # Đánh dấu lỗi cho file hiện tại
                    if self.current_file_index < len(self.selected_files_list):
                        file_data = self.selected_files_list[self.current_file_index]
                        file_data['processing_status'] = "Lỗi"
                        self.update_file_status_in_tree(file_data)
                        print(f"Đã đánh dấu file {file_data['filename']} là Lỗi (không thể chọn ngôn ngữ)")
                    
                    # Quay về trang ban đầu nếu có
                    if self.initial_url and self.driver and self.is_driver_alive():
                        try:
                            print(f"Đang quay về trang ban đầu: {self.initial_url}")
                            self.driver.get(self.initial_url)
                            import time
                            time.sleep(1)
                            print("Đã quay về trang ban đầu")
                        except Exception as e2:
                            print(f"Lỗi khi quay về trang ban đầu: {e2}")
                    
                    # Chuyển sang file tiếp theo
                    self.current_file_index += 1
                    if self.current_file_index < len(self.selected_files_list):
                        print("Chuyển sang file tiếp theo...")
                        self.root.after(2000, self.process_next_file)
                    else:
                        print("\n=== Đã xử lý xong tất cả các file! ===")
                        # Hiển thị thông báo hoàn thành
                        total_files = len(self.selected_files_list)
                        success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                        error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                        message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                        self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
                
        except Exception as e:
            error_msg = str(e)
            if "invalid session" not in error_msg.lower() and "session" not in error_msg.lower():
                print(f"Lỗi khi chờ element goog-te-combo: {error_msg}")
            # Đánh dấu lỗi cho file hiện tại
            if self.current_file_index < len(self.selected_files_list):
                file_data = self.selected_files_list[self.current_file_index]
                file_data['processing_status'] = "Lỗi"
                self.update_file_status_in_tree(file_data)
            # Chuyển sang file tiếp theo nếu có lỗi
            self.current_file_index += 1
            if self.current_file_index < len(self.selected_files_list):
                self.root.after(1000, self.process_next_file)
            else:
                print("\n=== Đã xử lý xong tất cả các file! ===")
                # Hiển thị thông báo hoàn thành
                total_files = len(self.selected_files_list)
                success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
    
    def check_tr_element(self):
        """Kiểm tra xem table có id là trasrt có dữ liệu không"""
        if not self.driver or not self.is_driver_alive():
            return
        
        try:
            print("Đang kiểm tra table có id 'trasrt' có dữ liệu...")
            wait = WebDriverWait(self.driver, 10)
            import time
            
            # Tìm table có id là trasrt
            table_found = False
            has_data = False
            
            try:
                # Tìm table bằng ID
                table_element = wait.until(
                    EC.presence_of_element_located((By.ID, "trasrt"))
                )
                print("Đã tìm thấy table với id 'trasrt'!")
                table_found = True
                
                # Kiểm tra xem table có dữ liệu không (có rows/tr bên trong)
                # Chờ một chút để dữ liệu load
                time.sleep(1)
                
                try:
                    # Tìm các thẻ tr bên trong table
                    tr_elements = table_element.find_elements(By.TAG_NAME, "tr")
                    
                    # Kiểm tra xem có tr nào có dữ liệu không (bỏ qua header)
                    for tr in tr_elements:
                        # Kiểm tra xem row này có phải là header không (có thẻ <th>)
                        try:
                            th_elements = tr.find_elements(By.TAG_NAME, "th")
                            if th_elements:
                                # Nếu có thẻ <th> thì là header, bỏ qua
                                print(f"Bỏ qua row header (có {len(th_elements)} thẻ <th>)")
                                continue
                        except:
                            pass
                        
                        # Kiểm tra xem row này có thẻ <td> với dữ liệu không
                        try:
                            td_elements = tr.find_elements(By.TAG_NAME, "td")
                            if td_elements:
                                # Kiểm tra xem có td nào có text không rỗng không
                                for td in td_elements:
                                    td_text = td.text.strip() if td.text else ""
                                    if td_text:  # Nếu có text trong td thì có dữ liệu
                                        has_data = True
                                        print(f"Đã tìm thấy dữ liệu trong table (row có {len(td_elements)} cột với dữ liệu)")
                                        break
                                if has_data:
                                    break
                        except Exception as e:
                            print(f"Lỗi khi kiểm tra td trong row: {e}")
                    
                    if not has_data:
                        print("Table 'trasrt' tồn tại nhưng không có dữ liệu (chỉ có header hoặc row rỗng)")
                except Exception as e:
                    print(f"Lỗi khi kiểm tra dữ liệu trong table: {e}")
                    
            except:
                # Thử tìm bằng CSS selector
                try:
                    table_element = wait.until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "#trasrt"))
                    )
                    print("Đã tìm thấy table với id 'trasrt' (bằng CSS selector)!")
                    table_found = True
                    
                    # Kiểm tra dữ liệu
                    time.sleep(1)
                    try:
                        tr_elements = table_element.find_elements(By.TAG_NAME, "tr")
                        # Kiểm tra xem có tr nào có dữ liệu không (bỏ qua header)
                        for tr in tr_elements:
                            # Kiểm tra xem row này có phải là header không (có thẻ <th>)
                            try:
                                th_elements = tr.find_elements(By.TAG_NAME, "th")
                                if th_elements:
                                    # Nếu có thẻ <th> thì là header, bỏ qua
                                    print(f"Bỏ qua row header (có {len(th_elements)} thẻ <th>)")
                                    continue
                            except:
                                pass
                            
                            # Kiểm tra xem row này có thẻ <td> với dữ liệu không
                            try:
                                td_elements = tr.find_elements(By.TAG_NAME, "td")
                                if td_elements:
                                    # Kiểm tra xem có td nào có text không rỗng không
                                    for td in td_elements:
                                        td_text = td.text.strip() if td.text else ""
                                        if td_text:  # Nếu có text trong td thì có dữ liệu
                                            has_data = True
                                            print(f"Đã tìm thấy dữ liệu trong table (row có {len(td_elements)} cột với dữ liệu)")
                                            break
                                    if has_data:
                                        break
                            except Exception as e:
                                print(f"Lỗi khi kiểm tra td trong row: {e}")
                        
                        if not has_data:
                            print("Table 'trasrt' tồn tại nhưng không có dữ liệu (chỉ có header hoặc row rỗng)")
                    except Exception as e:
                        print(f"Lỗi khi kiểm tra dữ liệu trong table: {e}")
                except:
                    print("Không tìm thấy table với id 'trasrt'")
            
            if table_found and has_data:
                # Nếu tìm thấy table và có dữ liệu, tiếp tục với các bước tiếp theo
                print("Table 'trasrt' đã có dữ liệu, tiếp tục các bước tiếp theo...")
                self.root.after(500, self.click_language_button)
            else:
                # Nếu không tìm thấy table hoặc không có dữ liệu, đánh dấu lỗi và chuyển file tiếp theo
                if not table_found:
                    print("Không tìm thấy table 'trasrt', bỏ qua file này và chuyển sang file tiếp theo...")
                else:
                    print("Table 'trasrt' không có dữ liệu, bỏ qua file này và chuyển sang file tiếp theo...")
                
                if self.current_file_index < len(self.selected_files_list):
                    file_data = self.selected_files_list[self.current_file_index]
                    file_data['processing_status'] = "Lỗi"
                    self.update_file_status_in_tree(file_data)
                    reason = "không tìm thấy table 'trasrt'" if not table_found else "table 'trasrt' không có dữ liệu"
                    print(f"Đã đánh dấu file {file_data['filename']} là Lỗi ({reason})")
                
                # Quay về trang ban đầu nếu có
                if self.initial_url and self.driver and self.is_driver_alive():
                    try:
                        print(f"Đang quay về trang ban đầu: {self.initial_url}")
                        self.driver.get(self.initial_url)
                        time.sleep(1)
                        print("Đã quay về trang ban đầu")
                    except Exception as e2:
                        print(f"Lỗi khi quay về trang ban đầu: {e2}")
                
                # Chuyển sang file tiếp theo
                self.current_file_index += 1
                if self.current_file_index < len(self.selected_files_list):
                    print("Chuyển sang file tiếp theo...")
                    self.root.after(2000, self.process_next_file)
                else:
                    print("\n=== Đã xử lý xong tất cả các file! ===")
                    # Hiển thị thông báo hoàn thành
                    total_files = len(self.selected_files_list)
                    success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                    error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                    message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                    self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
                    
        except Exception as e:
            error_msg = str(e)
            if "invalid session" not in error_msg.lower() and "session" not in error_msg.lower():
                print(f"Lỗi khi kiểm tra table 'trasrt': {error_msg}")
            # Đánh dấu lỗi cho file hiện tại
            if self.current_file_index < len(self.selected_files_list):
                file_data = self.selected_files_list[self.current_file_index]
                file_data['processing_status'] = "Lỗi"
                self.update_file_status_in_tree(file_data)
            # Chuyển sang file tiếp theo nếu có lỗi
            self.current_file_index += 1
            if self.current_file_index < len(self.selected_files_list):
                self.root.after(1000, self.process_next_file)
            else:
                print("\n=== Đã xử lý xong tất cả các file! ===")
                # Hiển thị thông báo hoàn thành
                total_files = len(self.selected_files_list)
                success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
    
    def click_language_button(self):
        """Tìm và click nút có thẻ i với class fa fa-language"""
        if not self.driver or not self.is_driver_alive():
            return
        
        try:
            print("Đang tìm nút fa fa-language...")
            wait = WebDriverWait(self.driver, 10)
            
            # Tìm nút có thẻ i với class fa fa-language
            language_button = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "i.fa.fa-language"))
            )
            print("Đã tìm thấy nút fa fa-language!")
            
            # Scroll đến element
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", language_button)
            import time
            time.sleep(0.1)
            
            # Click vào nút
            print("Đang click vào nút fa fa-language...")
            try:
                language_button.click()
                print("Đã click bằng cách thông thường")
            except:
                try:
                    self.driver.execute_script("arguments[0].click();", language_button)
                    print("Đã click bằng JavaScript")
                except Exception as e:
                    print(f"Không thể click vào nút: {e}")
                    return
            
            # Chờ thẻ h4 với class skiptranslate success-msg xuất hiện
            print("Đang chờ thẻ h4.skiptranslate.success-msg...")
            self.root.after(500, self.wait_for_success_msg)
            
        except Exception as e:
            print(f"Lỗi khi tìm/click nút fa fa-language: {e}")
            import traceback
            traceback.print_exc()
            # Đánh dấu lỗi cho file hiện tại
            if self.current_file_index < len(self.selected_files_list):
                file_data = self.selected_files_list[self.current_file_index]
                file_data['processing_status'] = "Lỗi"
                self.update_file_status_in_tree(file_data)
            # Chuyển sang file tiếp theo nếu có lỗi
            self.current_file_index += 1
            if self.current_file_index < len(self.selected_files_list):
                self.root.after(1000, self.process_next_file)
            else:
                print("\n=== Đã xử lý xong tất cả các file! ===")
                # Hiển thị thông báo hoàn thành
                total_files = len(self.selected_files_list)
                success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
    
    def wait_for_success_msg(self):
        """Chờ thẻ h4 với class skiptranslate success-msg xuất hiện, sau đó click nút download"""
        if not self.driver or not self.is_driver_alive():
            return
        
        # Lấy file hiện tại để cập nhật trạng thái
        current_file_data = None
        if self.current_file_index < len(self.selected_files_list):
            current_file_data = self.selected_files_list[self.current_file_index]
        
        try:
            print("Đang chờ thẻ h4.skiptranslate.success-msg...")
            wait = WebDriverWait(self.driver, 30)  # Chờ tối đa 30 giây
            
            # Chờ thẻ h4 xuất hiện (nhưng không bắt buộc)
            try:
                success_msg = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "h4.skiptranslate.success-msg"))
                )
                print("Đã tìm thấy thẻ h4.skiptranslate.success-msg!")
                # KHÔNG đánh dấu thành công ở đây, sẽ đánh dấu sau khi có file download
                
                # Sau khi tìm thấy, click nút download
                print("Đang tìm nút fa fa-download...")
                self.root.after(500, self.click_download_button)
            except:
                # Không tìm thấy success-msg, quay về trang ban đầu
                print("Không tìm thấy thẻ h4.skiptranslate.success-msg, quay về trang ban đầu...")
                if current_file_data:
                    current_file_data['processing_status'] = "Lỗi"
                    self.update_file_status_in_tree(current_file_data)
                
                # Quay về trang ban đầu (chỉ dùng driver hiện tại, không tạo mới)
                if self.initial_url and self.driver and self.is_driver_alive():
                    try:
                        print(f"Đang quay về trang ban đầu: {self.initial_url}")
                        # Chỉ navigate về URL, không tạo driver mới
                        self.driver.get(self.initial_url)
                        # Đợi trang load xong
                        import time
                        time.sleep(1)
                        print("Đã quay về trang ban đầu")
                    except Exception as e:
                        print(f"Lỗi khi quay về trang ban đầu: {e}")
                        # Nếu driver bị lỗi, đánh dấu và chuyển file tiếp theo
                        if "invalid session" in str(e).lower() or "session" in str(e).lower():
                            print("Driver session đã bị đóng, không thể tiếp tục")
                            self.driver = None
                
                # Chuyển sang file tiếp theo
                self.current_file_index += 1
                if self.current_file_index < len(self.selected_files_list):
                    print("Chuyển sang file tiếp theo...")
                    # Kiểm tra driver còn sống trước khi tiếp tục
                    if self.driver and self.is_driver_alive():
                        self.root.after(2000, self.process_next_file)
                    else:
                        print("Driver không còn hoạt động, dừng xử lý")
                        messagebox.showwarning("Cảnh báo", "Trình duyệt đã bị đóng. Vui lòng mở lại trang web.")
                else:
                    print("\n=== Đã xử lý xong tất cả các file! ===")
                    # Hiển thị thông báo hoàn thành
                    total_files = len(self.selected_files_list)
                    success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
                    error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
                    message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
                    self.root.after(0, lambda m=message: (messagebox.showinfo("Hoàn thành", m), self.update_open_button_text()))
            
        except Exception as e:
            print(f"Lỗi khi chờ success-msg: {e}")
            # Đánh dấu lỗi
            if current_file_data:
                current_file_data['processing_status'] = "Lỗi"
                self.update_file_status_in_tree(current_file_data)
            # Vẫn thử click download nếu có
            self.root.after(1000, self.click_download_button)
    
    def click_download_button(self):
        """Tìm và click nút có thẻ i với class fa fa-download"""
        if not self.driver or not self.is_driver_alive():
            return
        
        try:
            print("Đang tìm nút fa fa-download...")
            wait = WebDriverWait(self.driver, 10)
            
            # Tìm nút có thẻ i với class fa fa-download
            download_button = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "i.fa.fa-download"))
            )
            print("Đã tìm thấy nút fa fa-download!")
            
            # Scroll đến element
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", download_button)
            import time
            time.sleep(0.1)
            
            # Click vào nút
            print("Đang click vào nút fa fa-download...")
            try:
                download_button.click()
                print("Đã click nút download bằng cách thông thường")
            except:
                try:
                    self.driver.execute_script("arguments[0].click();", download_button)
                    print("Đã click nút download bằng JavaScript")
                except Exception as e:
                    print(f"Không thể click vào nút download: {e}")
                    # Tiếp tục với file tiếp theo
                    self.root.after(1000, self.wait_for_download_and_next)
                    return
            
            # Chờ file download và click nút fa fa-file
            print("Đang chờ file download...")
            self.root.after(1500, self.wait_for_download_and_next)
            
        except Exception as e:
            print(f"Lỗi khi tìm/click nút fa fa-download: {e}")
            import traceback
            traceback.print_exc()
            # Tiếp tục với file tiếp theo
            self.root.after(1000, self.wait_for_download_and_next)
    
    def get_language_code(self):
        """Lấy mã ngôn ngữ từ dropdown ngôn ngữ dịch"""
        target_lang = self.target_language_var.get()
        lang_codes = {
            "Việt": "vi",
            "English": "en",
            "中文": "zh",
            "日本語": "ja",
            "한국어": "ko",
            "Français": "fr",
            "Deutsch": "de",
            "Español": "es",
            "Português": "pt",
            "Русский": "ru"
        }
        return lang_codes.get(target_lang, "vi")  # Mặc định là "vi"
    
    def get_download_folder(self):
        """Lấy đường dẫn thư mục download mặc định"""
        # Thử lấy từ Chrome preferences hoặc dùng thư mục download mặc định
        download_folder = os.path.join(os.path.expanduser("~"), "Downloads")
        
        # Kiểm tra xem có thể lấy từ Chrome preferences không
        try:
            if self.driver:
                # Thử lấy từ Chrome options
                prefs = self.driver.capabilities.get('goog:chromeOptions', {}).get('prefs', {})
                if 'download.default_directory' in prefs:
                    download_folder = prefs['download.default_directory']
        except:
            pass
        
        return download_folder
    
    def rename_downloaded_file(self):
        """Đổi tên file download với đuôi ngôn ngữ. Trả về True nếu tìm thấy file, False nếu không."""
        try:
            import time
            download_folder = self.get_download_folder()
            lang_code = self.get_language_code()
            
            if not self.current_uploaded_filename:
                print("Không có tên file gốc để đổi tên")
                return False
            
            print(f"Đang tìm file download trong: {download_folder}")
            print(f"Tên file gốc: {self.current_uploaded_filename}")
            print(f"Mã ngôn ngữ dịch: {lang_code}")
            
            # Đợi lâu hơn để file download xong (có thể cần thời gian)
            max_wait = 10  # Chờ tối đa 10 giây
            wait_interval = 0.5
            waited = 0
            
            while waited < max_wait:
                time.sleep(wait_interval)
                waited += wait_interval
                
                # Tìm file mới nhất trong thư mục download
                if not os.path.exists(download_folder):
                    print(f"Thư mục download không tồn tại: {download_folder}")
                    continue
                
                # Lấy danh sách file .srt trong thư mục download
                srt_files = [f for f in os.listdir(download_folder) if f.endswith('.srt')]
                
                if not srt_files:
                    continue
                
                # Tìm file mới nhất (theo thời gian sửa đổi)
                latest_file = max(
                    [os.path.join(download_folder, f) for f in srt_files],
                    key=os.path.getmtime
                )
                
                # Kiểm tra xem file có được tạo trong 5 giây gần đây không
                file_age = time.time() - os.path.getmtime(latest_file)
                if file_age > 5:
                    continue
                
                # Tìm file dựa trên tên file gốc (có thể có đuôi ngôn ngữ gốc)
                original_name = os.path.basename(latest_file)
                name_without_ext = os.path.splitext(original_name)[0]
                extension = os.path.splitext(original_name)[1]
                
                # Lấy tên file gốc không có đuôi ngôn ngữ
                source_filename_no_ext = Path(self.current_uploaded_filename).stem
                # Loại bỏ đuôi ngôn ngữ nếu có (ví dụ: movie_en -> movie)
                source_base = re.sub(r'_[a-z]{2}$', '', source_filename_no_ext)
                
                # Kiểm tra xem file download có khớp với tên file gốc không
                if source_base.lower() not in name_without_ext.lower():
                    # Thử tìm file có tên gần giống
                    matching_files = [f for f in srt_files if source_base.lower() in f.lower()]
                    if matching_files:
                        latest_file = max(
                            [os.path.join(download_folder, f) for f in matching_files],
                            key=os.path.getmtime
                        )
                        original_name = os.path.basename(latest_file)
                        name_without_ext = os.path.splitext(original_name)[0]
                    else:
                        print(f"Không tìm thấy file khớp với tên gốc: {source_base}")
                        continue
                
                # Loại bỏ đuôi ngôn ngữ cũ nếu có (ví dụ: movie_en -> movie)
                name_without_ext = re.sub(r'_[a-z]{2}$', '', name_without_ext)
                
                # Tạo tên file mới với đuôi ngôn ngữ dịch
                new_name = f"{name_without_ext}_{lang_code}{extension}"
                new_path = os.path.join(download_folder, new_name)
                
                # Kiểm tra xem đã có đuôi ngôn ngữ dịch chưa
                if f"_{lang_code}" in original_name:
                    print(f"File đã có đuôi ngôn ngữ dịch: {original_name}")
                    return True
                
                # Đổi tên file
                if os.path.exists(new_path):
                    # Nếu file đã tồn tại, thêm số vào cuối
                    counter = 1
                    while os.path.exists(new_path):
                        new_name = f"{name_without_ext}_{lang_code}_{counter}{extension}"
                        new_path = os.path.join(download_folder, new_name)
                        counter += 1
                
                os.rename(latest_file, new_path)
                print(f"✓ Đã đổi tên file: {original_name} -> {os.path.basename(new_path)}")
                return True
            
            print(f"Không tìm thấy file download sau {max_wait} giây")
            return False
                
        except Exception as e:
            print(f"Lỗi khi đổi tên file download: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def wait_for_download_and_next(self):
        """Chờ file download và click nút fa fa-file, sau đó tiếp tục file tiếp theo"""
        if not self.driver or not self.is_driver_alive():
            return
        
        # Lấy file hiện tại để cập nhật trạng thái
        current_file_data = None
        if self.current_file_index < len(self.selected_files_list):
            current_file_data = self.selected_files_list[self.current_file_index]
        
        try:
            # Đợi một chút để file download bắt đầu
            import time
            time.sleep(2)
            
            # Đổi tên file download sau khi đã download và kiểm tra xem có file không
            file_found = self.rename_downloaded_file()
            
            # Cập nhật trạng thái dựa trên việc có file download hay không
            if current_file_data:
                if file_found:
                    current_file_data['processing_status'] = "Thành công"
                    print("✓ Đã tìm thấy file download, đánh dấu Thành công")
                else:
                    current_file_data['processing_status'] = "Lỗi"
                    print("✗ Không tìm thấy file download, đánh dấu Lỗi")
                self.update_file_status_in_tree(current_file_data)
            
            # Tìm và click nút fa fa-file
            print("Đang tìm nút fa fa-file...")
            wait = WebDriverWait(self.driver, 10)
            
            try:
                file_button = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "i.fa.fa-file"))
                )
                print("Đã tìm thấy nút fa fa-file!")
                
                # Scroll đến element
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", file_button)
                time.sleep(0.1)
                
                # Click vào nút
                print("Đang click vào nút fa fa-file...")
                try:
                    file_button.click()
                    print("Đã click nút fa fa-file bằng cách thông thường")
                except:
                    try:
                        self.driver.execute_script("arguments[0].click();", file_button)
                        print("Đã click nút fa fa-file bằng JavaScript")
                    except Exception as e:
                        print(f"Không thể click vào nút fa fa-file: {e}")
            except Exception as e:
                print(f"Không tìm thấy nút fa fa-file: {e}")
            
            # Chuyển sang file tiếp theo
            self.current_file_index += 1
            print(f"\nChuyển sang file tiếp theo (index: {self.current_file_index})...")
            
            # Đợi một chút rồi tiếp tục với file tiếp theo
            self.root.after(1000, self.process_next_file)
            
        except Exception as e:
            print(f"Lỗi khi chờ download và click fa fa-file: {e}")
            # Đánh dấu lỗi nếu chưa đánh dấu
            if current_file_data and current_file_data.get('processing_status') != "Thành công":
                current_file_data['processing_status'] = "Lỗi"
                self.update_file_status_in_tree(current_file_data)
            # Vẫn tiếp tục với file tiếp theo
            self.current_file_index += 1
            self.root.after(1000, self.process_next_file)
    
    def process_next_file(self):
        """Xử lý file tiếp theo trong danh sách"""
        # Kiểm tra driver còn sống không
        if not self.driver or not self.is_driver_alive():
            print("Driver không còn hoạt động, không thể tiếp tục xử lý file")
            messagebox.showwarning("Cảnh báo", "Trình duyệt đã bị đóng. Vui lòng mở lại trang web.")
            return
        
        # Kiểm tra xem còn file nào không
        if self.current_file_index >= len(self.selected_files_list):
            print("\n=== Đã xử lý xong tất cả các file! ===")
            # Hiển thị thông báo hoàn thành và cập nhật nút thành "Tiếp tục" nếu còn file lỗi
            total_files = len(self.selected_files_list)
            success_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Thành công')
            error_count = sum(1 for f in self.selected_files_list if f.get('processing_status') == 'Lỗi')
            message = f"Đã xử lý xong tất cả {total_files} file!\n\nThành công: {success_count}\nLỗi: {error_count}"
            def _show_done_and_update():
                messagebox.showinfo("Hoàn thành", message)
                self.update_open_button_text()
            self.root.after(0, _show_done_and_update)
            return
        
        # Đảm bảo đang ở trang ban đầu trước khi upload file tiếp theo
        if self.initial_url and self.driver and self.is_driver_alive():
            try:
                current_url = self.driver.current_url
                # Nếu không phải trang ban đầu, quay về
                if current_url != self.initial_url and not self.initial_url in current_url:
                    print(f"Đang quay về trang ban đầu để upload file tiếp theo...")
                    self.driver.get(self.initial_url)
                    import time
                    time.sleep(1)  # Đợi trang load
            except Exception as e:
                print(f"Lỗi khi kiểm tra/quay về trang ban đầu: {e}")
        
        # Bắt đầu upload file tiếp theo
        print(f"\nBắt đầu xử lý file tiếp theo...")
        self.root.after(1000, self.auto_upload_file)
    
    def __del__(self):
        """Đóng trình duyệt khi thoát"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass


def main():
    root = tk.Tk()
    app = SRTManagerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

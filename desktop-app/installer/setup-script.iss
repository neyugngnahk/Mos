[Setup]
AppName=MOS Exam Environment
AppVersion=1.0
DefaultDirName={autopf}\MOSExamEnvironment
DefaultGroupName=MOS Exam Environment
UninstallDisplayIcon={app}\MOSExam.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
OutputBaseFilename=MOS_Exam_Setup

[Files]
; Sao chép file .exe đã đóng gói vào thư mục cài đặt
Source: "..\dist\MOSExam.exe"; DestDir: "{app}"

[Icons]
Name: "{group}\MOS Exam Environment"; Filename: "{app}\MOSExam.exe"
Name: "{autodesktop}\MOS Exam Environment"; Filename: "{app}\MOSExam.exe"

[Registry]
; Dòng này tạo ra giao thức "mosexam"
Root: HKCR; Subkey: "mosexam"; ValueType: string; ValueName: ""; ValueData: "URL:MOS Exam Protocol"; Flags: uninsdeletekey
Root: HKCR; Subkey: "mosexam"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""

; Dòng này chỉ định lệnh sẽ được thực thi khi một link mosexam:// được nhấn
Root: HKCR; Subkey: "mosexam\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\MOSExam.exe"" ""%1"""
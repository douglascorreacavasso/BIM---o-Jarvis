"""Native notification area icon. No hooks; all click events delivered via a queue."""
import ctypes,threading,os
from ctypes import wintypes as W
if os.name!='nt':raise RuntimeError('Windows tray only')
U=ctypes.WinDLL('user32',use_last_error=True);K=ctypes.WinDLL('kernel32',use_last_error=True);S=ctypes.WinDLL('shell32',use_last_error=True)
LRESULT=ctypes.c_ssize_t;WNDPROC=ctypes.WINFUNCTYPE(LRESULT,W.HWND,W.UINT,W.WPARAM,W.LPARAM)
WM_APP=0x8000;MSG_TRAY=WM_APP+41;MSG_TOOLTIP=WM_APP+42
NIM_ADD=0;NIM_MODIFY=1;NIM_DELETE=2;NIF_MESSAGE=1;NIF_ICON=2;NIF_TIP=4
WM_CLOSE=0x10;WM_DESTROY=2;WM_LBUTTONUP=0x202;WM_LBUTTONDBLCLK=0x203;WM_RBUTTONUP=0x205
class GUID(ctypes.Structure):_fields_=[('Data1',W.DWORD),('Data2',W.WORD),('Data3',W.WORD),('Data4',ctypes.c_ubyte*8)]
class NID(ctypes.Structure):
    _fields_=[('cbSize',W.DWORD),('hWnd',W.HWND),('uID',W.UINT),('uFlags',W.UINT),('uCallbackMessage',W.UINT),('hIcon',W.HICON),('szTip',W.WCHAR*128),('dwState',W.DWORD),('dwStateMask',W.DWORD),('szInfo',W.WCHAR*256),('uTimeoutOrVersion',W.UINT),('szInfoTitle',W.WCHAR*64),('dwInfoFlags',W.DWORD),('guidItem',GUID),('hBalloonIcon',W.HICON)]
class WC(ctypes.Structure):
    _fields_=[('style',W.UINT),('lpfnWndProc',WNDPROC),('cbClsExtra',ctypes.c_int),('cbWndExtra',ctypes.c_int),('hInstance',W.HINSTANCE),('hIcon',W.HICON),('hCursor',W.HANDLE),('hbrBackground',W.HBRUSH),('lpszMenuName',W.LPCWSTR),('lpszClassName',W.LPCWSTR)]
U.DefWindowProcW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM];U.DefWindowProcW.restype=LRESULT
U.RegisterClassW.argtypes=[ctypes.POINTER(WC)];U.RegisterClassW.restype=ctypes.c_ushort
U.CreateWindowExW.argtypes=[W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,W.HWND,W.HMENU,W.HINSTANCE,W.LPVOID];U.CreateWindowExW.restype=W.HWND
K.GetModuleHandleW.argtypes=[W.LPCWSTR];K.GetModuleHandleW.restype=W.HINSTANCE
U.LoadImageW.argtypes=[W.HINSTANCE,W.LPCWSTR,W.UINT,ctypes.c_int,ctypes.c_int,W.UINT];U.LoadImageW.restype=W.HANDLE
S.Shell_NotifyIconW.argtypes=[W.DWORD,ctypes.POINTER(NID)];S.Shell_NotifyIconW.restype=W.BOOL
U.CreatePopupMenu.restype=W.HMENU;U.AppendMenuW.argtypes=[W.HMENU,W.UINT,ctypes.c_size_t,W.LPCWSTR];U.AppendMenuW.restype=W.BOOL
U.TrackPopupMenu.argtypes=[W.HMENU,W.UINT,ctypes.c_int,ctypes.c_int,ctypes.c_int,W.HWND,W.LPVOID];U.TrackPopupMenu.restype=W.UINT
U.DestroyMenu.argtypes=[W.HMENU];U.GetCursorPos.argtypes=[ctypes.POINTER(W.POINT)];U.SetForegroundWindow.argtypes=[W.HWND]
U.PostMessageW.argtypes=[W.HWND,W.UINT,W.WPARAM,W.LPARAM];U.DestroyWindow.argtypes=[W.HWND]
U.DestroyIcon.argtypes=[W.HICON];U.DestroyIcon.restype=W.BOOL
U.GetMessageW.argtypes=[ctypes.POINTER(W.MSG),W.HWND,W.UINT,W.UINT];U.GetMessageW.restype=ctypes.c_int
U.TranslateMessage.argtypes=[ctypes.POINTER(W.MSG)];U.DispatchMessageW.argtypes=[ctypes.POINTER(W.MSG)];U.DispatchMessageW.restype=LRESULT
U.RegisterWindowMessageW.argtypes=[W.LPCWSTR];U.RegisterWindowMessageW.restype=W.UINT
class Tray:
    def __init__(self,icon,events):
        self.icon_path=str(icon);self.events=events;self.hwnd=None;self.icon=None;self.added=False;self.error=None;self.tip='BIM V3 • consultando estado';self.paused=False;self.ready=threading.Event();self.thread=threading.Thread(target=self._run,daemon=True,name='bim-tray')
    def start(self):
        self.thread.start();self.ready.wait(5);return self.added
    def _nid(self,flags):
        n=NID();n.cbSize=ctypes.sizeof(NID);n.hWnd=self.hwnd;n.uID=1;n.uFlags=flags;n.uCallbackMessage=MSG_TRAY;n.hIcon=self.icon;n.szTip=self.tip[:127];return n
    def _add(self):
        n=self._nid(NIF_MESSAGE|NIF_ICON|NIF_TIP);self.added=bool(S.Shell_NotifyIconW(NIM_ADD,ctypes.byref(n)));return self.added
    def update(self,tip,paused=False):
        self.tip=str(tip)[:127];self.paused=bool(paused)
        if self.hwnd:U.PostMessageW(self.hwnd,MSG_TOOLTIP,0,0)
    def _menu(self):
        menu=U.CreatePopupMenu();items=[(5,'Conversar com BIM'),(1,'Painel de supervisão'),(2,'Voltar à bolha'),(3,'Retomar supervisão' if self.paused else 'Pausar supervisão'),(4,'Sair do BIM')]
        try:
            for i,label in items:U.AppendMenuW(menu,0,i,label)
            pt=W.POINT();U.GetCursorPos(ctypes.byref(pt));U.SetForegroundWindow(self.hwnd)
            cmd=U.TrackPopupMenu(menu,0x100|0x80|0x2,pt.x,pt.y,0,self.hwnd,None)
            if cmd in (1,2,3,4,5):self.events.put({1:'open',2:'bubble',3:'toggle',4:'exit',5:'chat'}[cmd])
            U.PostMessageW(self.hwnd,0,0,0)
        finally:U.DestroyMenu(menu)
    def _run(self):
        try:
            taskbar=U.RegisterWindowMessageW('TaskbarCreated')
            @WNDPROC
            def proc(hwnd,msg,wp,lp):
                if msg==taskbar:self._add();return 0
                if msg==MSG_TOOLTIP:
                    n=self._nid(NIF_TIP);S.Shell_NotifyIconW(NIM_MODIFY,ctypes.byref(n));return 0
                if msg==MSG_TRAY:
                    if lp in (WM_LBUTTONUP,WM_LBUTTONDBLCLK):self.events.put('chat')
                    elif lp==WM_RBUTTONUP:self._menu()
                    return 0
                if msg==WM_CLOSE:
                    n=self._nid(0);S.Shell_NotifyIconW(NIM_DELETE,ctypes.byref(n));U.DestroyWindow(hwnd);return 0
                if msg==WM_DESTROY:U.PostQuitMessage(0);return 0
                return U.DefWindowProcW(hwnd,msg,wp,lp)
            self._proc=proc;h=K.GetModuleHandleW(None);name='BIMCompanionTray'+str(os.getpid());wc=WC();wc.lpfnWndProc=proc;wc.hInstance=h;wc.lpszClassName=name
            if not U.RegisterClassW(ctypes.byref(wc)):raise OSError(ctypes.get_last_error(),'RegisterClass')
            self.hwnd=U.CreateWindowExW(0,name,'BIM V3 Tray',0,0,0,0,0,None,None,h,None)
            if not self.hwnd:raise OSError(ctypes.get_last_error(),'CreateWindow')
            self.icon=U.LoadImageW(None,self.icon_path,1,32,32,0x10)
            if not self.icon:raise OSError('Icon cannot be loaded')
            self._add();self.ready.set()
            message=W.MSG()
            while U.GetMessageW(ctypes.byref(message),None,0,0)>0:
                U.TranslateMessage(ctypes.byref(message));U.DispatchMessageW(ctypes.byref(message))
        except Exception as e:self.error=str(e);self.ready.set()
        finally:
            if self.icon:U.DestroyIcon(self.icon)
            self.hwnd=None;self.added=False
    def close(self):
        if self.hwnd:U.PostMessageW(self.hwnd,WM_CLOSE,0,0)
        self.thread.join(3)

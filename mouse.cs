using System; using System.Runtime.InteropServices; using System.Threading;
// Native mouse and keyboard input for draw.ps1 (SendInput). Every click first checks that the
// window under the cursor belongs to the target process.
public static class S {
  [StructLayout(LayoutKind.Sequential)] struct MI { public int dx, dy, data, flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] struct IN { public int type; public MI mi; }
  [StructLayout(LayoutKind.Sequential)] struct KI { public short vk, scan; public int flags, time; public IntPtr extra; public int pad1, pad2; }
  [StructLayout(LayoutKind.Sequential)] struct INK { public int type; public KI ki; }
  [DllImport("user32.dll", SetLastError = true)] static extern uint SendInput(uint n, INK[] i, int size);
  static void K(short vk, short scan, int flags) {
    INK[] a = new INK[1]; a[0].type = 1; a[0].ki.vk = vk; a[0].ki.scan = scan; a[0].ki.flags = flags;
    if (SendInput(1, a, Marshal.SizeOf(typeof(INK))) != 1) throw new Exception("SendInput (keyboard) refused (code " + Marshal.GetLastWin32Error() + ")");
  }
  public static void Key(short vk) { K(vk, 0, 0); K(vk, 0, 2); }
  public static void Ctrl(short vk) { K(0x11, 0, 0); K(vk, 0, 0); K(vk, 0, 2); K(0x11, 0, 2); }
  public static void CtrlA() { K(0x11, 0, 0); K(0x41, 0, 0); K(0x41, 0, 2); K(0x11, 0, 2); }
  public static void Type(string t) { foreach (char c in t) { K(0, (short)c, 4); K(0, (short)c, 6); } }
  // Sets a color through Paint's "Edit colors" dialog: button (mx,my), hex field (hx,hy), OK (ox,oy)
  public static string Color(int pid, string hex, int mx, int my, int hx, int hy, int ox, int oy, int open) {
    if (!Owns(pid, mx, my)) return "STOP: a window other than Paint is at (" + mx + "," + my + ")";
    Click(mx, my, open);
    if (!Owns(pid, hx, hy) || !Owns(pid, ox, oy)) return "STOP: the color dialog is not there";
    Click(hx, hy, 30); CtrlA(); Type(hex); Key(0x09); Thread.Sleep(40);
    Click(ox, oy, 120);
    return "";
  }
  [DllImport("user32.dll", SetLastError = true)] static extern uint SendInput(uint n, IN[] i, int size);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int p);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] static extern int GetSystemMetrics(int i);
  public struct PT { public int x, y; }
  [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(PT p);
  [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h, int f);
  // True if the visible window at (x,y) belongs to process pid
  public static bool Owns(int pid, int x, int y) {
    PT p; p.x = x; p.y = y;
    IntPtr top = GetAncestor(WindowFromPoint(p), 2); int id; GetWindowThreadProcessId(top, out id);
    return id == pid;
  }
  static void Send(int x, int y, int flags) {
    int w = GetSystemMetrics(0), h = GetSystemMetrics(1);
    IN[] a = new IN[1];
    a[0].type = 0;
    a[0].mi.dx = (int)((x * 65535L + w / 2) / (w - 1));
    a[0].mi.dy = (int)((y * 65535L + h / 2) / (h - 1));
    a[0].mi.flags = flags | 0x8000 | 0x0001; // ABSOLUTE | MOVE
    if (SendInput(1, a, Marshal.SizeOf(typeof(IN))) != 1) throw new Exception("SendInput refused (code " + Marshal.GetLastWin32Error() + ")");
  }
  public static void Move(int x, int y) { Send(x, y, 0); }
  public static void Click(int x, int y, int p) { Send(x, y, 0); Thread.Sleep(6); Send(x, y, 0x0002); Thread.Sleep(6); Send(x, y, 0x0004); Thread.Sleep(p); }
  public static void Drag(int x0, int y0, int x1, int y1, int p) {
    Send(x0, y0, 0); Thread.Sleep(6); Send(x0, y0, 0x0002); Thread.Sleep(10);
    for (int i = 1; i <= 3; i++) { Send(x0 + (x1 - x0) * i / 3, y0 + (y1 - y0) * i / 3, 0); Thread.Sleep(8); }
    Thread.Sleep(6); Send(x1, y1, 0x0004); Thread.Sleep(p);
  }

  // Draws a series of boxes (x0,y0,x1,y1 flattened, in screen pixels) with the tool at (tx,ty).
  // Before each box: a click on the bucket (sx,sy) to commit the previous shape, then on the tool.
  // Checks before each box that every point it will click belongs to pid; otherwise returns the error without clicking.
  public static string Shapes(int pid, int[] b, int sx, int sy, int tx, int ty, int p) {
    for (int i = 0; i + 3 < b.Length; i += 4) {
      int[] pts = { sx, sy, tx, ty, b[i], b[i + 1], b[i + 2], b[i + 3] };
      for (int j = 0; j < pts.Length; j += 2)
        if (!Owns(pid, pts[j], pts[j + 1])) return "STOP: a window other than Paint is at (" + pts[j] + "," + pts[j + 1] + ")";
      Click(sx, sy, p); Click(tx, ty, p);
      Drag(b[i], b[i + 1], b[i + 2], b[i + 3], p);
    }
    return "";
  }
}

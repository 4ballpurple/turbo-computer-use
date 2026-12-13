using System; using System.Runtime.InteropServices; using System.Threading;
public static class S {
  [StructLayout(LayoutKind.Sequential)] struct MI { public int dx, dy, data, flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] struct IN { public int type; public MI mi; }
  [StructLayout(LayoutKind.Sequential)] struct KI { public short vk, scan; public int flags, time; public IntPtr extra; public int pad1, pad2; }
  [StructLayout(LayoutKind.Sequential)] struct INK { public int type; public KI ki; }
  [DllImport("user32.dll", SetLastError = true)] static extern uint SendInput(uint n, INK[] i, int size);
  static void K(short vk, short scan, int flags) {
    INK[] a = new INK[1]; a[0].type = 1; a[0].ki.vk = vk; a[0].ki.scan = scan; a[0].ki.flags = flags;
    if (SendInput(1, a, Marshal.SizeOf(typeof(INK))) != 1) throw new Exception("SendInput clavier refusé (code " + Marshal.GetLastWin32Error() + ")");
  }
  public static void Key(short vk) { K(vk, 0, 0); K(vk, 0, 2); }
  public static void Ctrl(short vk) { K(0x11, 0, 0); K(vk, 0, 0); K(vk, 0, 2); K(0x11, 0, 2); }
  public static void CtrlA() { K(0x11, 0, 0); K(0x41, 0, 0); K(0x41, 0, 2); K(0x11, 0, 2); }
  public static void Type(string t) { foreach (char c in t) { K(0, (short)c, 4); K(0, (short)c, 6); } }
  // Règle une couleur par la boîte « Modifier les couleurs » : bouton (mx,my), champ hexa (hx,hy), OK (ox,oy)
  public static string Color(int pid, string hex, int mx, int my, int hx, int hy, int ox, int oy, int open) {
    if (!Owns(pid, mx, my)) return "ARRÊT: autre fenêtre que Paint en (" + mx + "," + my + ")";
    Click(mx, my, open);
    if (!Owns(pid, hx, hy) || !Owns(pid, ox, oy)) return "ARRÊT: la boîte des couleurs n'est pas là";
    Click(hx, hy, 30); CtrlA(); Type(hex); Key(0x09); Thread.Sleep(40);
    Click(ox, oy, 120);
    return "";
  }
  [DllImport("user32.dll", SetLastError = true)] static extern uint SendInput(uint n, IN[] i, int size);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int p);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, int f, int e);
  [DllImport("user32.dll")] static extern int GetSystemMetrics(int i);
  public struct PT { public int x, y; }
  [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(PT p);
  [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h, int f);
  // Vrai si la fenêtre visible au point (x,y) appartient au processus pid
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
    if (SendInput(1, a, Marshal.SizeOf(typeof(IN))) != 1) throw new Exception("SendInput refusé (code " + Marshal.GetLastWin32Error() + ")");
  }
  public static void Move(int x, int y) { Send(x, y, 0); }
  public static void Click(int x, int y, int p) { Send(x, y, 0); Thread.Sleep(6); Send(x, y, 0x0002); Thread.Sleep(6); Send(x, y, 0x0004); Thread.Sleep(p); }
  public static void Drag(int x0, int y0, int x1, int y1, int p) {
    Send(x0, y0, 0); Thread.Sleep(6); Send(x0, y0, 0x0002); Thread.Sleep(10);
    for (int i = 1; i <= 3; i++) { Send(x0 + (x1 - x0) * i / 3, y0 + (y1 - y0) * i / 3, 0); Thread.Sleep(8); }
    Thread.Sleep(6); Send(x1, y1, 0x0004); Thread.Sleep(p);
  }

  // Trace une suite de boîtes (x0,y0,x1,y1 à plat, en pixels écran) avec l'outil (tx,ty).
  // Avant chaque boîte : clic sur le seau (sx,sy) pour valider la forme précédente, puis sur l'outil.
  // Vérifie à chaque clic que la fenêtre sous la souris appartient à pid ; sinon renvoie l'erreur sans cliquer.
  public static string Shapes(int pid, int[] b, int sx, int sy, int tx, int ty, int p) {
    for (int i = 0; i + 3 < b.Length; i += 4) {
      if (!Owns(pid, sx, sy) || !Owns(pid, tx, ty) || !Owns(pid, b[i], b[i + 1]) || !Owns(pid, b[i + 2], b[i + 3]))
        return "ARRÊT: autre fenêtre que Paint en (" + b[i] + "," + b[i + 1] + ")";
      Click(sx, sy, p); Click(tx, ty, p);
      Drag(b[i], b[i + 1], b[i + 2], b[i + 3], p);
    }
    return "";
  }
}

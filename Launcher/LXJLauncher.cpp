// LXJ-558 native launcher recreation (Win32 + GDI+).  This replaces the HTML preview as the
// deliverable: a real Windows window/client chrome at the fixed-size CN2025 skin geometry
// (1149x667), reading the 8 TGA-derived PNGs + the board snapshot from embedded RCDATA.
//
// Coordinates come from moxiang-study/client/Image/Autopatch/CN/skin.txt (see
// Docs/launcher_preview/launcher_layout.json): start (887,495,195x68), close (1112,155,16x16),
// minimize (1082,155,16x16), progressbar (507,445,565x14), combobox (517,539,152x100),
// checkbox (681,539,20x20), htmlview (456,178,678x204).
//
// It is a local recreation preview: no network / auto-update / game launch.  The 进入游戏 button
// shows a status message; the window controls / checkbox / resolution list are real.
//
// LXJ-560: the window is WS_EX_LAYERED with LWA_COLORKEY(RGB(255,0,0)).  The red-keyed area of
// bg.tga is NOT painted: the owner's blue in screenshot 03 is their pure-colour desktop showing
// through.  Do not fill a window background colour.
//
// Build: powershell -ExecutionPolicy Bypass -File Launcher\build.ps1

#define _WIN32_WINNT 0x0A00
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <windowsx.h>
#include <objbase.h>
#include <objidl.h>
#include <gdiplus.h>
#include <string>
#include <cstdint>

#pragma comment(lib, "gdiplus.lib")
#pragma comment(lib, "ole32.lib")
#pragma comment(lib, "user32.lib")
#pragma comment(lib, "gdi32.lib")

#include "resource.h"

namespace
{
	const int kWidth = 1149;
	const int kHeight = 667;

	HINSTANCE gInstance = nullptr;
	ULONG_PTR gGdiToken = 0;
	HWND gWnd = nullptr;

	Gdiplus::Bitmap* gBg = nullptr;
	Gdiplus::Bitmap* gStart = nullptr;
	Gdiplus::Bitmap* gClose = nullptr;
	Gdiplus::Bitmap* gMinimize = nullptr;
	Gdiplus::Bitmap* gBar = nullptr;
	Gdiplus::Bitmap* gResolution = nullptr;
	Gdiplus::Bitmap* gScrollbar = nullptr;
	Gdiplus::Bitmap* gChoice = nullptr;
	Gdiplus::Bitmap* gBoard = nullptr;

	const wchar_t* const kResolutions[] = {
		L"1024 X 768", L"1280 X 720", L"1280 X 800",
		L"1440 X 900", L"1600 X 900", L"1920 X 1080"
	};
	const int kResolutionCount = 6;
	int gResolutionIndex = 3;       // 1440 X 900 = owner screenshot 03
	bool gResolutionOpen = false;
	bool gWindowed = true;          // Choice.tga checked cell (owner screenshot 03)

	bool gHoverStart = false;
	bool gHoverClose = false;
	bool gHoverMinimize = false;
	bool gHoverCheckbox = false;
	bool gHoverResolution = false;

	enum MouseDown { MD_NONE = 0, MD_START, MD_CLOSE, MD_MINIMIZE };
	int gMouseDown = MD_NONE;

	bool gTrackingMouse = false;
	std::wstring gToast;
	ULONGLONG gToastUntil = 0;
	const UINT_PTR kToastTimer = 1;

	// --- geometry (skin.txt / owner shot 03) ---------------------------------------------------
	bool InRect(int x, int y, int w, int h, POINT p)
	{
		return p.x >= x && p.x < x + w && p.y >= y && p.y < y + h;
	}
	bool OverStart(POINT p)      { return InRect(887, 495, 195, 68, p); }
	bool OverClose(POINT p)      { return InRect(1112, 155, 16, 16, p); }
	bool OverMinimize(POINT p)   { return InRect(1082, 155, 16, 16, p); }
	bool OverCheckbox(POINT p)   { return InRect(681, 539, 20, 20, p); }
	bool OverResolution(POINT p) { return InRect(517, 539, 152, 20, p); }
	const int kListItemHeight = 16;
	const int kListTop = 559;
	const int kListHeight = 100;
	int ResolutionItemAt(POINT p)
	{
		if (!gResolutionOpen || p.x < 517 || p.x >= 517 + 152)
		{
			return -1;
		}
		int rel = p.y - kListTop - 2;
		if (rel < 0)
		{
			return -1;
		}
		int item = rel / kListItemHeight;
		return (item >= 0 && item < kResolutionCount) ? item : -1;
	}
	bool IsInteractive(POINT p)
	{
		return OverStart(p) || OverClose(p) || OverMinimize(p) || OverCheckbox(p) || OverResolution(p);
	}

	// --- embedded PNG loading -------------------------------------------------------------------
	Gdiplus::Bitmap* LoadPngResource(int id)
	{
		HRSRC res = FindResourceW(gInstance, MAKEINTRESOURCEW(id), RT_RCDATA);
		if (!res)
		{
			return nullptr;
		}
		DWORD size = SizeofResource(gInstance, res);
		HGLOBAL loaded = LoadResource(gInstance, res);
		void* ptr = loaded ? LockResource(loaded) : nullptr;
		if (!ptr || !size)
		{
			return nullptr;
		}
		HGLOBAL mem = GlobalAlloc(GMEM_MOVEABLE, size);
		if (!mem)
		{
			return nullptr;
		}
		void* dst = GlobalLock(mem);
		if (!dst)
		{
			GlobalFree(mem);
			return nullptr;
		}
		memcpy(dst, ptr, size);
		GlobalUnlock(mem);
		IStream* stream = nullptr;
		if (FAILED(CreateStreamOnHGlobal(mem, TRUE, &stream)) || !stream)
		{
			GlobalFree(mem);
			return nullptr;
		}
		Gdiplus::Bitmap* bmp = Gdiplus::Bitmap::FromStream(stream, FALSE);
		stream->Release(); // the stream owns mem (bDeleteOnRelease = TRUE)
		if (bmp && bmp->GetLastStatus() != Gdiplus::Ok)
		{
			delete bmp;
			bmp = nullptr;
		}
		return bmp;
	}

	void LoadImages()
	{
		gBg = LoadPngResource(IDR_BG);
		gStart = LoadPngResource(IDR_GAMESTART);
		gClose = LoadPngResource(IDR_CLOSE);
		gMinimize = LoadPngResource(IDR_MINIMIZE);
		gBar = LoadPngResource(IDR_BAR);
		gResolution = LoadPngResource(IDR_RESOLUTION);
		gScrollbar = LoadPngResource(IDR_SCROLLBAR);
		gChoice = LoadPngResource(IDR_CHOICE);
		gBoard = LoadPngResource(IDR_BOARD);
	}

	void FreeImages()
	{
		delete gBg; gBg = nullptr;
		delete gStart; gStart = nullptr;
		delete gClose; gClose = nullptr;
		delete gMinimize; gMinimize = nullptr;
		delete gBar; gBar = nullptr;
		delete gResolution; gResolution = nullptr;
		delete gScrollbar; gScrollbar = nullptr;
		delete gChoice; gChoice = nullptr;
		delete gBoard; gBoard = nullptr;
	}

	// --- GDI+ drawing helpers ------------------------------------------------------------------
	void DrawText(Gdiplus::Graphics& g, const wchar_t* text, float left, float top, float sizePx,
		Gdiplus::Color color, bool rightAlign = false)
	{
		Gdiplus::FontFamily family(L"SimSun");
		Gdiplus::Font font(&family, sizePx, Gdiplus::FontStyleRegular, Gdiplus::UnitPixel);
		Gdiplus::SolidBrush brush(color);
		Gdiplus::StringFormat fmt;
		fmt.SetFormatFlags(Gdiplus::StringFormatFlagsNoWrap);
		if (rightAlign)
		{
			fmt.SetAlignment(Gdiplus::StringAlignmentFar);
		}
		g.DrawString(text, -1, &font, Gdiplus::PointF(left, top), &fmt, &brush);
	}

	void ShowToast(HWND hwnd, const std::wstring& message)
	{
		gToast = message;
		gToastUntil = GetTickCount64() + 2600;
		SetTimer(hwnd, kToastTimer, 2600, nullptr);
	}

	void DrawToast(Gdiplus::Graphics& g)
	{
		if (gToast.empty() || GetTickCount64() >= gToastUntil)
		{
			return;
		}
		Gdiplus::FontFamily family(L"Microsoft YaHei");
		Gdiplus::Font font(&family, 13.f, Gdiplus::FontStyleRegular, Gdiplus::UnitPixel);
		Gdiplus::RectF measured;
		g.MeasureString(gToast.c_str(), -1, &font, Gdiplus::PointF(0.f, 0.f), &measured);
		float w = measured.Width + 30.f;
		float h = measured.Height + 14.f;
		float x = (kWidth - w) * 0.5f;
		float y = kHeight - h - 18.f;
		Gdiplus::SolidBrush bg(Gdiplus::Color(226, 0, 0, 0));
		g.FillRectangle(&bg, x, y, w, h);
		Gdiplus::Pen border(Gdiplus::Color(255, 179, 139, 69), 1.f);
		g.DrawRectangle(&border, x, y, w, h);
		Gdiplus::SolidBrush ink(Gdiplus::Color(255, 255, 231, 160));
		Gdiplus::StringFormat fmt;
		fmt.SetAlignment(Gdiplus::StringAlignmentCenter);
		fmt.SetLineAlignment(Gdiplus::StringAlignmentCenter);
		fmt.SetFormatFlags(Gdiplus::StringFormatFlagsNoWrap);
		g.DrawString(gToast.c_str(), -1, &font, Gdiplus::RectF(x, y, w, h), &fmt, &ink);
	}

	void DrawScene(Gdiplus::Graphics& g)
	{
		g.SetSmoothingMode(Gdiplus::SmoothingModeNone);
		g.SetInterpolationMode(Gdiplus::InterpolationModeNearestNeighbor);
		g.SetTextRenderingHint(Gdiplus::TextRenderingHintAntiAliasGridFit);

		// LXJ-560: the old blue fill was WRONG - the blue in owner shot 03 is the owner's pure-colour
		// desktop showing through a colour-keyed window.  Fill the colour key (pure red, the same
		// key bg.tga uses) and let WS_EX_LAYERED + LWA_COLORKEY make those pixels transparent.
		Gdiplus::SolidBrush keyFill(Gdiplus::Color(255, 255, 0, 0));
		g.FillRectangle(&keyFill, 0, 0, kWidth, kHeight);

		if (gBg)
		{
			g.DrawImage(gBg, 0, 0, kWidth, kHeight);
		}
		if (gBoard)
		{
			g.DrawImage(gBoard, 456, 178, 678, 204);
		}
		if (gBar)
		{
			g.DrawImage(gBar, Gdiplus::Rect(507, 445, 565, 14), 0, 0, (INT)gBar->GetWidth(), (INT)gBar->GetHeight(), Gdiplus::UnitPixel);
		}

		// 更新完成 / version (white-grey 13 px; the skin only supplies the controls, these texts
		// are drawn by the launcher around them - positions from owner screenshot 03).
		Gdiplus::Color labelInk(255, 216, 216, 216);
		DrawText(g, L"更新完成", 507.f, 417.f, 13.f, labelInk);
		DrawText(g, L"CMK26122301", 1055.f, 417.f, 13.f, labelInk, true);

		// button "start": GameStart.tga = 3 x 195x68 states.
		if (gStart)
		{
			int sx = gMouseDown == MD_START ? 390 : (gHoverStart ? 195 : 0);
			g.DrawImage(gStart, Gdiplus::Rect(887, 495, 195, 68), sx, 0, 195, 68, Gdiplus::UnitPixel);
		}
		// close / minimize: 48x16 = 3 x 16x16 states.
		if (gClose)
		{
			int sx = gMouseDown == MD_CLOSE ? 32 : (gHoverClose ? 16 : 0);
			g.DrawImage(gClose, Gdiplus::Rect(1112, 155, 16, 16), sx, 0, 16, 16, Gdiplus::UnitPixel);
		}
		if (gMinimize)
		{
			int sx = gMouseDown == MD_MINIMIZE ? 32 : (gHoverMinimize ? 16 : 0);
			g.DrawImage(gMinimize, Gdiplus::Rect(1082, 155, 16, 16), sx, 0, 16, 16, Gdiplus::UnitPixel);
		}
		// resolution combobox (closed width 152 x height 20 from Resolution.tga)
		if (gResolution)
		{
			g.DrawImage(gResolution, Gdiplus::Rect(517, 539, 152, 20), 0, 0, (INT)gResolution->GetWidth(), (INT)gResolution->GetHeight(), Gdiplus::UnitPixel);
		}
		DrawText(g, kResolutions[gResolutionIndex], 526.f, 541.f, 12.f, Gdiplus::Color(255, 214, 214, 214));
		// checkbox: Choice.tga = unchecked (0,0,20,20) + checked (20,0,20,20)
		if (gChoice)
		{
			g.DrawImage(gChoice, Gdiplus::Rect(681, 539, 20, 20), gWindowed ? 20 : 0, 0, 20, 20, Gdiplus::UnitPixel);
		}

		if (gResolutionOpen)
		{
			Gdiplus::SolidBrush listBg(Gdiplus::Color(250, 8, 8, 10));
			g.FillRectangle(&listBg, 517, kListTop, 152, kListHeight);
			Gdiplus::Pen listBorder(Gdiplus::Color(255, 90, 90, 90), 1.f);
			g.DrawRectangle(&listBorder, 517, kListTop, 152, kListHeight);
			for (int i = 0; i < kResolutionCount; ++i)
			{
				int iy = kListTop + 2 + i * kListItemHeight;
				if (i == gResolutionIndex)
				{
					Gdiplus::SolidBrush sel(Gdiplus::Color(255, 48, 48, 48));
					g.FillRectangle(&sel, 518, iy, 150, kListItemHeight);
				}
				DrawText(g, kResolutions[i], 527.f, (float)(iy - 1), 12.f,
					Gdiplus::Color(255, 215, 215, 215));
			}
		}
		DrawToast(g);
	}

	void Paint(HWND hwnd)
	{
		PAINTSTRUCT ps;
		HDC hdc = BeginPaint(hwnd, &ps);
		HDC mem = CreateCompatibleDC(hdc);
		HBITMAP bmp = CreateCompatibleBitmap(hdc, kWidth, kHeight);
		HGDIOBJ old = SelectObject(mem, bmp);
		{
			Gdiplus::Graphics g(mem);
			DrawScene(g);
		}
		BitBlt(hdc, 0, 0, kWidth, kHeight, mem, 0, 0, SRCCOPY);
		SelectObject(mem, old);
		DeleteObject(bmp);
		DeleteDC(mem);
		EndPaint(hwnd, &ps);
	}

	bool AnyHoverChanged(POINT p)
	{
		bool hs = OverStart(p), hc = OverClose(p), hm = OverMinimize(p), hb = OverCheckbox(p), hr = OverResolution(p);
		bool changed = hs != gHoverStart || hc != gHoverClose || hm != gHoverMinimize || hb != gHoverCheckbox || hr != gHoverResolution;
		gHoverStart = hs; gHoverClose = hc; gHoverMinimize = hm; gHoverCheckbox = hb; gHoverResolution = hr;
		return changed;
	}

	void ResetHovers()
	{
		gHoverStart = gHoverClose = gHoverMinimize = gHoverCheckbox = gHoverResolution = false;
	}

	void OnMouseDown(HWND hwnd, POINT p)
	{
		if (gResolutionOpen)
		{
			int item = ResolutionItemAt(p);
			if (item >= 0)
			{
				gResolutionIndex = item;
				gResolutionOpen = false;
				ShowToast(hwnd, std::wstring(L"分辨率已切到 ") + kResolutions[item] + L"（本地复刻预览，不改游戏设置）");
			}
			else
			{
				gResolutionOpen = false;
			}
			InvalidateRect(hwnd, nullptr, FALSE);
			return;
		}
		if (OverStart(p))
		{
			gMouseDown = MD_START;
			SetCapture(hwnd);
		}
		else if (OverClose(p))
		{
			gMouseDown = MD_CLOSE;
			SetCapture(hwnd);
		}
		else if (OverMinimize(p))
		{
			gMouseDown = MD_MINIMIZE;
			SetCapture(hwnd);
		}
		else if (OverCheckbox(p))
		{
			gWindowed = !gWindowed;
			ShowToast(hwnd, gWindowed ? L"窗口模式：已勾选（本地复刻预览）" : L"窗口模式：已取消（本地复刻预览）");
		}
		else if (OverResolution(p))
		{
			gResolutionOpen = true;
		}
		InvalidateRect(hwnd, nullptr, FALSE);
	}

	void OnMouseUp(HWND hwnd, POINT p)
	{
		int down = gMouseDown;
		gMouseDown = MD_NONE;
		if (GetCapture() == hwnd)
		{
			ReleaseCapture();
		}
		if (down == MD_START && OverStart(p))
		{
			ShowToast(hwnd, L"进入游戏（本地复刻预览：不启动游戏客户端）");
		}
		else if (down == MD_CLOSE && OverClose(p))
		{
			PostMessageW(hwnd, WM_CLOSE, 0, 0);
			return;
		}
		else if (down == MD_MINIMIZE && OverMinimize(p))
		{
			ShowWindow(hwnd, SW_MINIMIZE);
		}
		InvalidateRect(hwnd, nullptr, FALSE);
	}

	LRESULT CALLBACK WndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp)
	{
		switch (msg)
		{
		case WM_PAINT:
			Paint(hwnd);
			return 0;
		case WM_ERASEBKGND:
			return 1;
		case WM_MOUSEMOVE:
			{
				POINT p{ GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
				bool changed = AnyHoverChanged(p);
				if (!gTrackingMouse)
				{
					TRACKMOUSEEVENT tme{};
					tme.cbSize = sizeof(tme);
					tme.dwFlags = TME_LEAVE;
					tme.hwndTrack = hwnd;
					TrackMouseEvent(&tme);
					gTrackingMouse = true;
				}
				if (changed)
				{
					InvalidateRect(hwnd, nullptr, FALSE);
				}
				return 0;
			}
		case WM_MOUSELEAVE:
			gTrackingMouse = false;
			ResetHovers();
			InvalidateRect(hwnd, nullptr, FALSE);
			return 0;
		case WM_LBUTTONDOWN:
			{
				POINT p{ GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
				OnMouseDown(hwnd, p);
				return 0;
			}
		case WM_LBUTTONUP:
			{
				POINT p{ GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
				OnMouseUp(hwnd, p);
				return 0;
			}
		case WM_TIMER:
			if (wp == kToastTimer)
			{
				KillTimer(hwnd, kToastTimer);
				gToast.clear();
				InvalidateRect(hwnd, nullptr, FALSE);
				return 0;
			}
			break;
		case WM_KEYDOWN:
			if (wp == VK_ESCAPE)
			{
				if (gResolutionOpen)
				{
					gResolutionOpen = false;
					InvalidateRect(hwnd, nullptr, FALSE);
				}
				else
				{
					PostMessageW(hwnd, WM_CLOSE, 0, 0);
				}
				return 0;
			}
			if (wp == VK_RETURN)
			{
				ShowToast(hwnd, L"进入游戏（本地复刻预览：不启动游戏客户端）");
				InvalidateRect(hwnd, nullptr, FALSE);
				return 0;
			}
			break;
		case WM_SETCURSOR:
			if (LOWORD(lp) == HTCLIENT)
			{
				POINT p;
				GetCursorPos(&p);
				ScreenToClient(hwnd, &p);
				if (IsInteractive(p) || ResolutionItemAt(p) >= 0)
				{
					SetCursor(LoadCursor(nullptr, IDC_HAND));
					return TRUE;
				}
			}
			break;
		case WM_NCHITTEST:
			{
				POINT p{ GET_X_LPARAM(lp), GET_Y_LPARAM(lp) };
				ScreenToClient(hwnd, &p);
				// LXJ-560: the colour-keyed background pixels are transparent AND click-through.
				if (gBg && p.x >= 0 && p.y >= 0 && p.x < kWidth && p.y < kHeight)
				{
					Gdiplus::Color bgPixel;
					if (gBg->GetPixel(p.x, p.y, &bgPixel) == Gdiplus::Ok && bgPixel.GetA() == 0)
					{
						return HTTRANSPARENT;
					}
				}
				if (gResolutionOpen || IsInteractive(p))
				{
					return HTCLIENT;
				}
				return HTCAPTION; // drag the borderless window from the background art
			}
		case WM_NCLBUTTONDBLCLK:
			return 0;
		case WM_DESTROY:
			PostQuitMessage(0);
			return 0;
		}
		return DefWindowProcW(hwnd, msg, wp, lp);
	}
}

int APIENTRY wWinMain(HINSTANCE instance, HINSTANCE, PWSTR, int show)
{
	gInstance = instance;
	SetProcessDPIAware();

	Gdiplus::GdiplusStartupInput input;
	if (Gdiplus::GdiplusStartup(&gGdiToken, &input, nullptr) != Gdiplus::Ok)
	{
		MessageBoxW(nullptr, L"GDI+ 初始化失败", L"新墨香 启动器", MB_ICONERROR);
		return 1;
	}
	LoadImages();

	WNDCLASSEXW wc{};
	wc.cbSize = sizeof(wc);
	wc.lpfnWndProc = WndProc;
	wc.hInstance = instance;
	wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
	wc.hIcon = LoadIcon(nullptr, IDI_APPLICATION);
	wc.lpszClassName = L"LXJLauncherWindow";
	RegisterClassExW(&wc);

	RECT work{};
	SystemParametersInfoW(SPI_GETWORKAREA, 0, &work, 0);
	int x = work.left + ((work.right - work.left) - kWidth) / 2;
	int y = work.top + ((work.bottom - work.top) - kHeight) / 2;
	if (x < work.left) x = work.left;
	if (y < work.top) y = work.top;

	// LXJ-560: WS_EX_LAYERED + LWA_COLORKEY(pure red) -> the red-keyed background area is really
	// transparent (the desktop / whatever is behind shows through and the mouse passes through it).
	gWnd = CreateWindowExW(WS_EX_APPWINDOW | WS_EX_LAYERED, wc.lpszClassName, L"新墨香 启动器（本地复刻）",
		WS_POPUP | WS_SYSMENU | WS_MINIMIZEBOX,
		x, y, kWidth, kHeight, nullptr, nullptr, instance, nullptr);
	if (!gWnd)
	{
		MessageBoxW(nullptr, L"创建启动器窗口失败", L"新墨香 启动器", MB_ICONERROR);
		FreeImages();
		Gdiplus::GdiplusShutdown(gGdiToken);
		return 1;
	}
	SetLayeredWindowAttributes(gWnd, RGB(255, 0, 0), 0, LWA_COLORKEY);
	ShowWindow(gWnd, show);
	UpdateWindow(gWnd);

	MSG msg{};
	while (GetMessageW(&msg, nullptr, 0, 0) > 0)
	{
		TranslateMessage(&msg);
		DispatchMessageW(&msg);
	}
	FreeImages();
	Gdiplus::GdiplusShutdown(gGdiToken);
	return (int)msg.wParam;
}

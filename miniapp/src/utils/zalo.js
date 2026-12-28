import {
  getStorage,
  getUserInfo,
  openShareSheet,
  scanQRCode,
  setStorage,
  showToast,
} from "zmp-sdk/apis";

/**
 * Scan QR code using Zalo native camera. Throws if running outside Zalo WebView.
 */
export async function zaloScanQR() {
  const res = await scanQRCode({});
  return res?.content || "";
}

/**
 * Get basic Zalo user info (id, name) available to individual Mini Apps.
 * Falls back to anonymous when previewing in a regular browser.
 */
export async function zaloGetReporterInfo() {
  try {
    const { userInfo } = await getUserInfo({ autoRequestPermission: true });
    if (userInfo?.id) {
      return {
        id: userInfo.id,
        name: userInfo.name || "Người dùng Zalo",
        avatar: userInfo.avatar || "",
      };
    }
  } catch {
    // Fallback for browser preview or declined permission
  }
  return { id: "anonymous", name: "Khách", avatar: "" };
}

/**
 * Share a scam warning directly to Zalo chat/groups via openShareSheet.
 * Falls back to Web Share API / clipboard on desktop browsers.
 */
export async function zaloShareWarning(title, description) {
  try {
    await openShareSheet({
      type: "link",
      data: {
        link: window.location.href,
        chatOnly: false,
      },
    });
    return true;
  } catch {
    const shareText = `${title}\n${description}\n(Kiểm tra bởi Lá Chắn Số - Zalo Mini App)`;
    if (navigator.share) {
      try {
        await navigator.share({ title, text: shareText });
        return true;
      } catch {
        // user cancelled
      }
    }
    if (navigator.clipboard) {
      await navigator.clipboard.writeText(shareText);
      return "copied";
    }
    return false;
  }
}

export async function zaloShowToast(message) {
  try {
    await showToast({ message });
  } catch {
    // No-op in browser
  }
}

export async function zaloLoadStorage(key, fallback = []) {
  try {
    const res = await getStorage({ keys: [key] });
    if (res && res[key]) {
      return JSON.parse(res[key]);
    }
  } catch {
    // Fallback to localStorage
  }
  try {
    return JSON.parse(localStorage.getItem(key) || JSON.stringify(fallback));
  } catch {
    return fallback;
  }
}

export async function zaloSaveStorage(key, value) {
  const serialized = JSON.stringify(value);
  try {
    await setStorage({ data: { [key]: serialized } });
  } catch {
    // Fallback to localStorage
  }
  try {
    localStorage.setItem(key, serialized);
  } catch {
    // Ignore quota errors
  }
}

// Minimal service worker — MV3 requires one but all core logic lives in content.js.
// This file exists as the required MV3 background context.

chrome.runtime.onInstalled.addListener(() => {
  console.log('[Saver] Extension installed.');
});

// Relay messages between content script contexts if needed in future phases.
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'ping') {
    sendResponse({ type: 'pong' });
  }
  return true;
});

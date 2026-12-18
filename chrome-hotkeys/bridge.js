'use strict';
if (['http://localhost:3001', 'http://127.0.0.1:3001'].includes(location.origin) &&
    (location.pathname === '/control' || location.pathname === '/')) {
  chrome.runtime.onMessage.addListener(({ command } = {}, sender) => {
    if (sender.id !== chrome.runtime.id || !['start', 'stop', 'interrupt'].includes(command)) return;
    document.dispatchEvent(new CustomEvent('ag2-cohost-global-hotkey', { detail: command }));
  });
}

'use strict';
const origins = new Set(['http://localhost:3001', 'http://127.0.0.1:3001']);
const commands = new Set(['start', 'stop', 'interrupt']);
chrome.commands.onCommand.addListener(async (command) => {
  if (!commands.has(command)) return;
  try {
    const tabs = await chrome.tabs.query({ url: ['http://localhost/*', 'http://127.0.0.1/*'] });
    const controls = tabs.filter(({ url }) => {
      if (!url) return false;
      const page = new URL(url);
      return origins.has(page.origin) && (page.pathname === '/control' || page.pathname === '/');
    });
    if (controls.length !== 1) {
      await chrome.action.setBadgeText({ text: 'TAB' });
      return;
    }
    await chrome.tabs.sendMessage(controls[0].id, { command });
    await chrome.action.setBadgeText({ text: '' });
  } catch {
    await chrome.action.setBadgeText({ text: 'TAB' });
  }
});

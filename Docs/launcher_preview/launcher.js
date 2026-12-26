/* LXJ-558 local launcher preview interactions.  No game process, updater or network is touched. */
(function () {
  'use strict';
  var launcher = document.getElementById('launcher');
  var toast = document.getElementById('toast');
  var toastTimer = null;

  function say(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.hidden = false;
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () { toast.hidden = true; }, 2600);
  }

  var resolution = document.getElementById('resolution');
  var resolutionList = document.getElementById('resolutionList');
  var resolutionLabel = document.getElementById('resolutionLabel');

  function setResolutionOpen(open) {
    if (!resolution || !resolutionList) return;
    resolutionList.hidden = !open;
    resolution.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  if (resolution && resolutionList) {
    resolution.addEventListener('click', function () {
      setResolutionOpen(resolutionList.hidden);
    });
    resolution.addEventListener('keydown', function (event) {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        setResolutionOpen(resolutionList.hidden);
      } else if (event.key === 'Escape') {
        setResolutionOpen(false);
      }
    });
    resolutionList.addEventListener('click', function (event) {
      var item = event.target.closest ? event.target.closest('li') : null;
      if (!item) return;
      if (resolutionLabel) resolutionLabel.textContent = item.getAttribute('data-value') || item.textContent;
      setResolutionOpen(false);
      say('分辨率已切到 ' + (resolutionLabel ? resolutionLabel.textContent : '') + '（预览，不改变游戏设置）');
    });
    document.addEventListener('click', function (event) {
      if (launcher && !resolution.contains(event.target) && !resolutionList.contains(event.target)) {
        setResolutionOpen(false);
      }
    });
  }

  var windowed = document.getElementById('windowed');
  if (windowed) {
    windowed.addEventListener('change', function () {
      say(windowed.checked ? '窗口模式：已勾选（预览，不改变游戏设置）' : '窗口模式：已取消（预览，不改变游戏设置）');
    });
  }

  var start = document.getElementById('startButton');
  if (start) {
    start.addEventListener('click', function () {
      say('进入游戏（本地复刻预览：不启动游戏客户端）');
    });
  }
  var closeButton = document.getElementById('closeButton');
  if (closeButton) {
    closeButton.addEventListener('click', function () {
      say('关闭（本地复刻预览：不关闭这个浏览器页面）');
    });
  }
  var minimizeButton = document.getElementById('minimizeButton');
  if (minimizeButton) {
    minimizeButton.addEventListener('click', function () {
      say('最小化（本地复刻预览：不隐藏这个浏览器页面）');
    });
  }
})();

import os, uuid, sqlite3, secrets, time, json, base64
from contextlib import closing
from datetime import datetime
from flask import Flask, request, jsonify, Response
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DB_PATH', os.path.join(BASE, 'dashboard.db'))
SESSION_SECONDS = 2 * 60 * 60
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

UNITS = ['Hour', 'Day', 'Month', 'Year', 'Lifetime']
DEFAULT_ADMIN_USER = '-@ShadowXcheatZz'
DEFAULT_ADMIN_PASS_HASH = 'scrypt:32768:8:1$ytqB0bcD1xPR0h7B$e3a7b965a93336ad98c1cd807ee87e7d4849b26a3b9ed9c71edabf4c36bd746b820030bed5216cb371ffd6e05ef39d18f105016ccd2f05c8c104683d31b7ac14'

INDEX_HTML = '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>ShadowXcheatZz | Reseller Portal</title>\n<style>\n:root{--bg:#0a0614;--panel:#120b22;--line:#2a1c4a;--txt:#ece8ff;--mut:#8f84b4;--acc:#8b5cf6;--acc2:#6d28d9;--red:#ff3b5c;--ok:#22c55e;--ease:cubic-bezier(.2,.8,.2,1)}\n*{box-sizing:border-box}\nhtml,body{margin:0;background:radial-gradient(ellipse at 50% -10%,#24124a 0%,var(--bg) 55%) fixed;color:var(--txt);font-family:Roboto,"Segoe UI",system-ui,-apple-system,sans-serif;font-size:14px;line-height:1.45;min-height:100%}\n.hidden{display:none!important}\nh1{font-size:18px;margin:0;font-weight:700}\nh2{font-size:15px;margin:0 0 12px;font-weight:600}\n.eyebrow{font-size:10px;letter-spacing:2px;color:var(--mut);text-transform:uppercase}\n.muted{color:var(--mut);font-size:12px}\n.mono{font-family:ui-monospace,Consolas,monospace;font-size:13px;word-break:break-all}\n.empty{text-align:center;color:var(--mut);padding:14px}\n\n/* login */\n.login-screen{position:fixed;inset:0;display:grid;place-items:center;padding:18px;z-index:20;transition:opacity .35s var(--ease)}\n.login-screen.leaving{opacity:0;transform:scale(.98)}\n.login-card{width:100%;max-width:340px;background:linear-gradient(180deg,#170e2e,#0e0820);border:1px solid var(--line);border-radius:18px;padding:26px 22px;box-shadow:0 0 40px rgba(139,92,246,.18);animation:cardIn .6s var(--ease)}\n.login-card .field{margin-top:12px}\n.login-hint{text-align:center;margin-top:16px;font-size:12px;color:#fff;font-weight:600}\n.login-loading{display:none;align-items:center;justify-content:center;gap:9px;margin:14px auto 0;color:#c9a8ff;font-size:12px;letter-spacing:1px}.login-loading.show{display:flex}.login-spinner{width:16px;height:16px;border:2px solid rgba(190,145,255,.25);border-top-color:#c47bff;border-right-color:#ffad55;border-radius:50%;animation:loginSpin .7s linear infinite;flex:0 0 auto}@keyframes loginSpin{to{transform:rotate(360deg)}}.login-card button:disabled{opacity:.78;cursor:wait;transform:none}\n@keyframes cardIn{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}\n\n/* app shell */\n.app{min-height:100vh}\n.app.entering{animation:appIn .55s var(--ease)}\n@keyframes appIn{from{opacity:0;transform:translateY(16px) scale(.99)}to{opacity:1;transform:none}}\n.wrap{max-width:1000px;margin:0 auto;padding:12px 14px 40px}\nheader{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:10px 0 14px;border-bottom:1px solid var(--line);margin-bottom:12px}\n.brand{font-size:16px;font-weight:700}\n.brand span{color:var(--acc)}\n.headright{display:flex;align-items:center;gap:8px;flex-wrap:wrap}\n.settings-trigger{width:42px;height:42px;display:grid;place-items:center;border:1px solid var(--line);border-radius:12px;background:linear-gradient(145deg,#1b1032,#0c0719);color:#c4a7ff;font-size:23px;cursor:pointer;box-shadow:0 5px 16px rgba(0,0,0,.25);transition:transform .18s var(--ease),border-color .2s,background .2s}\n.settings-trigger:hover{transform:translateY(-1px);border-color:var(--acc);background:linear-gradient(145deg,#29164a,#120b22)}\n.settings-trigger:active{transform:scale(.95)}\n.pill{font-size:12px;border:1px solid var(--line);background:#0c0719;border-radius:999px;padding:6px 12px;color:var(--mut)}\n.pill b{color:var(--txt)}\nfooter{text-align:center;color:#5b5080;font-size:11px;letter-spacing:1.5px;margin-top:24px}\n\n/* nav */\n#nav{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}\n#nav button{font:inherit;font-size:12px;font-weight:600;letter-spacing:.5px;padding:8px 13px;border-radius:10px;border:1px solid var(--line);background:#0c0719;color:var(--mut);cursor:pointer}\n#nav button.active{background:linear-gradient(135deg,var(--acc),var(--acc2));border-color:transparent;color:#fff;box-shadow:0 6px 18px rgba(139,92,246,.35)}\n#nav button:hover:not(.active){color:var(--txt);border-color:#3d2a66}\n\n.settings-backdrop{display:none;position:fixed;inset:0;background:rgba(0,0,0,.62);z-index:70;backdrop-filter:blur(3px)}\n.settings-backdrop.open{display:block}\n.settings-menu{display:block;position:fixed;z-index:71;left:0;top:0;bottom:0;width:min(310px,86vw);overflow-y:auto;padding:18px 14px 28px;background:linear-gradient(180deg,#170e2e,#090611);border-right:1px solid var(--line);box-shadow:18px 0 50px rgba(0,0,0,.55);transform:translateX(-105%);transition:transform .28s var(--ease);visibility:hidden}\n.settings-menu.open{transform:translateX(0);visibility:visible}\n.settings-menu button{display:block;width:100%;font:inherit;font-size:13px;font-weight:600;padding:11px 12px;margin:6px 0;border:1px solid var(--line);border-radius:10px;color:var(--mut);background:#120b22;cursor:pointer;text-align:left}\n.settings-menu button.active{background:linear-gradient(135deg,var(--acc),var(--acc2));color:#fff;border-color:transparent}\n.drawer-title{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:5px 2px 14px;margin-bottom:10px;border-bottom:1px solid var(--line)}\n.drawer-title b{font-size:15px}.drawer-section{font-size:10px;letter-spacing:1.6px;color:var(--mut);text-transform:uppercase;margin:16px 4px 6px}\n.drawer-actions{display:grid;grid-template-columns:1fr 1fr;gap:7px;margin-top:8px}.drawer-actions .btn{width:100%}\n.proof-image{display:block;max-width:100%;max-height:65vh;margin:10px auto;border-radius:12px}\n.ticket{border:1px solid var(--line);background:#0c0719;border-radius:12px;padding:12px;margin:10px 0}\n.ticket-message{padding:8px 10px;margin:7px 0;border-left:2px solid var(--acc);background:#120b22;border-radius:7px}\n.ticket-message small{color:var(--mut)}\n.download-item{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;padding:12px 0;border-bottom:1px solid #1d1338}\n/* pages + panels */\n.page{display:none}\n.page.active{display:block;animation:pageIn .45s var(--ease)}\n@keyframes pageIn{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}\n.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:12px}\n.panel{background:linear-gradient(180deg,#140c26,#0d0719);border:1px solid var(--line);border-radius:16px;padding:16px;margin-bottom:12px;transition:transform .3s var(--ease),box-shadow .3s var(--ease),border-color .3s}\n.panel:hover{border-color:#3d2a66;box-shadow:0 12px 28px rgba(0,0,0,.4)}\n.grid .panel{margin-bottom:0}\n.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px}\n.stat{background:#0d0719;border:1px solid var(--line);border-radius:14px;padding:12px}\n.stat small{display:block;color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:1px}\n.stat strong{display:block;font-size:20px;margin-top:4px;color:#fff}\n.notice{background:#0c0719;border:1px dashed #3d2a66;border-radius:12px;padding:10px 12px;font-size:12px;color:var(--mut);margin:10px 0}\n\n/* forms */\n.field{margin-bottom:10px}\n.field label{display:block;font-size:12px;color:var(--mut);margin-bottom:5px}\ninput,select,textarea{width:100%;font:inherit;font-size:14px;color:var(--txt);background:#05030b;border:1px solid var(--line);border-radius:10px;padding:10px 12px;outline:none;transition:border-color .25s,box-shadow .25s}\ninput:focus,select:focus,textarea:focus{border-color:var(--acc);box-shadow:0 0 0 3px rgba(139,92,246,.2)}\ntextarea{min-height:90px;font-family:ui-monospace,Consolas,monospace;font-size:13px}\n\n/* buttons */\n.btn{position:relative;overflow:hidden;font:inherit;font-size:13px;font-weight:600;padding:9px 14px;border-radius:10px;border:1px solid var(--line);background:#0c0719;color:var(--txt);cursor:pointer;transition:transform .18s var(--ease),box-shadow .25s var(--ease),filter .25s}\n.btn:hover{transform:translateY(-1px);filter:brightness(1.1)}\n.btn:active{transform:scale(.97)}\n.btn.primary{background:linear-gradient(135deg,var(--acc),var(--acc2));border-color:transparent;color:#fff;box-shadow:0 8px 20px rgba(139,92,246,.3)}\n.btn.primary:hover{box-shadow:0 10px 26px rgba(139,92,246,.45)}\n.btn.wide{display:block;width:100%;margin-top:8px}\n.btn.danger{border-color:#5a1a2a;color:#ff8ea0;background:#1a0a12}\n.btn.danger:hover{background:var(--red);color:#fff;border-color:transparent}\n.btn.gold{border-color:#4a3a10;color:#fbd46a}\n.ripple{position:absolute;border-radius:50%;background:rgba(255,255,255,.35);transform:scale(0);animation:rip .6s ease-out forwards;pointer-events:none}\n@keyframes rip{to{transform:scale(2.6);opacity:0}}\n\n/* tables */\n.tablewrap{overflow-x:auto}\ntable{width:100%;border-collapse:collapse;font-size:13px}\nth{text-align:left;font-size:11px;font-weight:600;color:var(--mut);text-transform:uppercase;letter-spacing:.8px;padding:8px 6px;border-bottom:1px solid var(--line)}\ntd{padding:9px 6px;border-bottom:1px solid #1d1338;vertical-align:middle;word-break:break-word}\ntbody tr{animation:rowIn .4s var(--ease) both}\n@keyframes rowIn{from{opacity:0;transform:translateX(-6px)}to{opacity:1;transform:none}}\n\n/* my keys dropdown */\n.mykeys-menu{display:none;background:#0c0719;border:1px solid var(--line);border-radius:14px;padding:12px;margin-bottom:12px;box-shadow:0 14px 32px rgba(0,0,0,.4)}\n.mykeys-menu.open{display:block;animation:pageIn .3s var(--ease)}\n.mykeys-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}\n.mykeys-actions{display:flex;gap:6px;flex-wrap:wrap}\n.mykeys-row{display:flex;justify-content:space-between;gap:10px;align-items:center;padding:9px 0;border-bottom:1px solid #1d1338}\n.mykeys-value{font-family:ui-monospace,Consolas,monospace;font-size:13px;word-break:break-all}\n.mykeys-empty{color:var(--mut);font-size:12px;padding:6px 0}\n\n/* toast */\n.toast{position:fixed;left:50%;bottom:18px;transform:translate(-50%,24px);opacity:0;background:#140c26;border:1px solid var(--acc);color:var(--txt);padding:10px 16px;border-radius:12px;font-size:13px;box-shadow:0 10px 30px rgba(0,0,0,.5);transition:opacity .35s var(--ease),transform .4s var(--ease);pointer-events:none;z-index:50;max-width:90vw}\n.toast.show{opacity:1;transform:translate(-50%,0)}\n@media(max-width:700px){.grid{grid-template-columns:1fr}.stats{grid-template-columns:1fr}}\n@media (prefers-reduced-motion: reduce){*,*::before,*::after{animation:none!important;transition:none!important}}\n.pricebox{display:flex;gap:10px;margin:12px 0}\n.pricebox>div{flex:1;background:#0c0719;border:1px solid var(--line);border-radius:14px;padding:12px}\n.pricebox small{color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:1px}\n.pricebox strong{display:block;font-size:22px;margin-top:4px;color:#fff}\n.keyrow{display:flex;justify-content:space-between;align-items:center;gap:10px;background:#0c0719;border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin:8px 0}\n.keyrow .pn{font-size:12px;color:#b79cff;font-weight:600;margin-bottom:3px}\n.keyrow .mono{font-size:14px;color:#fff}\n.link{color:#b79cff;cursor:pointer;text-decoration:underline;text-underline-offset:3px}\n.link:hover{color:#fff}\n.pos{color:#4ade80;font-weight:600}\n.neg{color:#ff8ea0;font-weight:600}\n.genbtn{margin-top:4px}\n#genMsg{margin-top:12px}\n\ninput:disabled{opacity:.5;cursor:not-allowed}\n.combo{position:relative}\n.combobox{cursor:pointer}\n.combo-list{display:none;position:absolute;left:0;right:0;top:calc(100% + 4px);z-index:30;max-height:240px;overflow-y:auto;background:#0c0719;border:1px solid var(--acc);border-radius:12px;box-shadow:0 14px 32px rgba(0,0,0,.55)}\n.combo-list.open{display:block}\n.combo-item{padding:11px 12px;cursor:pointer;border-bottom:1px solid #1d1338}\n.combo-item:last-child{border-bottom:0}\n.combo-item:hover{background:#1d1338}\n.combo-empty{padding:11px 12px;color:var(--mut)}\n.totalsmall{border:1px solid var(--line);background:#0c0719;border-radius:10px;padding:10px 14px;color:var(--mut);font-size:13px;white-space:nowrap}\n.totalsmall b{color:#fff;font-size:16px;margin-left:6px}\n.genbtn{margin-top:12px}\n.switch{display:inline-flex;align-items:center;gap:8px;font:inherit;font-size:12px;font-weight:600;padding:6px 8px 6px 12px;border-radius:999px;border:1px solid var(--line);background:#0c0719;color:var(--mut);cursor:pointer}\n.switch b{color:var(--txt)}\n.switch i{width:34px;height:20px;border-radius:999px;background:#2a1c4a;position:relative;transition:background .25s}\n.switch i::after{content:"";position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#fff;transition:transform .25s var(--ease)}\n.switch.on{border-color:var(--red)}\n.switch.on i{background:var(--red)}\n.switch.on i::after{transform:translateX(14px)}\n.maint{position:fixed;inset:0;z-index:40;display:none;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:24px;background:radial-gradient(ellipse at 50% 0,#24124a 0,#0a0614 60%)}\n.maint.show{display:flex}\n.maint .big{font-size:64px;margin-bottom:10px}\n.maint h1{font-size:26px;margin-bottom:8px}\n.maint p{max-width:340px;color:var(--mut);margin:0 0 20px}\n</style></head>\n<body>\n<section class="login-screen" id="loginScreen"><div class="login-card">\n<div class="eyebrow">FREE FIRE • RESELLER PORTAL</div>\n<h1 style="margin:8px 0 16px;font-size:20px;letter-spacing:.5px">RESELLER DASHBOARD LOGIN</h1>\n<form id="loginForm">\n<div class="field"><label>Username</label><input id="loginName" autocomplete="username" required placeholder="Username"></div>\n<div class="field"><label>Password</label><input id="loginPass" type="password" autocomplete="current-password" required placeholder="Password"></div>\n<button class="btn primary wide" id="loginSubmit" type="submit" style="letter-spacing:1px">SIGN IN →</button>\n<div class="login-loading" id="loginLoading" role="status" aria-live="polite"><span class="login-spinner" aria-hidden="true"></span><span>PLEASE WAIT...</span></div>\n</form>\n<div class="login-hint">&copy; ShadowXcheatZz</div>\n</div></section>\n\n<div class="app" id="app" style="display:none"><div class="wrap">\n<header>\n<div class="headright" style="justify-content:flex-start">\n<div class="brand">ShadowXcheatZz <span>Dashboard</span></div>\n</div>\n<div class="headright" style="margin-left:auto">\n<div class="pill">Balance <b id="balance">$0.00</b></div>\n<button class="settings-trigger" id="settingsToggle" type="button" aria-label="Open settings menu" title="Settings" onclick="toggleSettingsMenu()"><span aria-hidden="true">⚙</span></button>\n</div>\n</header>\n\n<div class="mykeys-menu" id="myKeysMenu">\n<div class="mykeys-head"><b>My keys</b><div class="mykeys-actions"><button class="btn primary" onclick="copyAllMyKeys()">Copy all</button><button class="btn" onclick="toggleMyKeysMenu(false)">Close</button></div></div>\n<div id="myKeysDropdownList"></div>\n</div>\n\n<nav id="nav"><button class="active" data-page="generator">Generate Key</button></nav>\n<div class="settings-backdrop" id="settingsBackdrop" onclick="toggleSettingsMenu(false)"></div>\n<aside class="settings-menu" id="settingsMenu" aria-label="Dashboard settings menu">\n<div class="drawer-title"><div><b>ShadowXcheatZz</b><div class="muted">Dashboard menu</div></div><button class="btn" type="button" onclick="toggleSettingsMenu(false)" style="width:auto;margin:0">✕</button></div>\n<div class="drawer-section">Reseller & customer</div>\n<button id="myKeysSettingsBtn" data-page="keys">My Keys</button>\n<button data-page="topup">Wallet / Top Up</button>\n<button data-page="support">Customer Support</button>\n<button data-page="downloads">Downloads</button>\n<button data-page="account" class="reseller-only">Account / Change Password</button>\n<div class="drawer-section admin-only">Admin controls</div>\n<button data-page="transactions" class="admin-only">Transactions</button>\n<button data-page="stock" class="admin-only">Stock & Products</button>\n<button data-page="admin" class="admin-only">Admin Management & Pricing</button>\n<button data-page="backup" class="admin-only">Backup / Restore</button>\n<div class="drawer-section admin-only">System</div>\n<div class="drawer-actions admin-only"><button class="switch" id="maintSwitch" onclick="toggleMaintenance()"><span>Maintenance <b id="maintState">OFF</b></span><i></i></button></div>\n<div class="drawer-section">Session</div>\n<button class="btn danger" type="button" onclick="logout()">Logout</button>\n</aside>\n\n<section class="page active" id="generator">\n<div class="panel">\n<h2>Generate Key</h2>\n<div class="grid" style="margin:0">\n<div class="field"><label>Product</label><div class="combo"><input id="productBox" class="combobox" placeholder="Select product" autocomplete="off"><div class="combo-list" id="productList"></div></div></div>\n<div class="field"><label>Subscription</label><div class="combo"><input id="durationBox" class="combobox" placeholder="Select product first" autocomplete="off" disabled><div class="combo-list" id="durationList"></div></div></div>\n</div>\n<div style="display:flex;gap:10px;align-items:flex-end">\n<div class="field" style="flex:1;max-width:160px;margin-bottom:0"><label>Quantity</label><input id="quantity" type="number" min="1" max="20" value="1"></div>\n<div class="totalsmall">Total <b id="totalSmall">—</b></div>\n</div>\n<button class="btn primary wide genbtn" id="genBtn" onclick="assignKeys()">Generate Key</button>\n<div class="notice" id="genMsg" style="display:none"></div>\n</div>\n<div class="panel hidden" id="purchasedPanel">\n<div class="mykeys-head"><h2 style="margin:0">Keys from this purchase</h2><div class="mykeys-actions"><button class="btn primary" onclick="copyPurchased()">Copy all</button></div></div>\n<div id="purchasedList"></div>\n</div>\n</section>\n\n<section class="page" id="keys">\n<div class="panel">\n<div class="mykeys-head"><h2 style="margin:0" id="keysTitle">My Keys</h2><div class="mykeys-actions"><button class="btn primary" onclick="copyAllKeysPage()">Copy all</button></div></div>\n<div class="tablewrap"><table><thead><tr><th>Product</th><th>Duration</th><th>Key</th><th>Owner</th><th>Date</th><th></th></tr></thead>\n<tbody id="myKeys"></tbody></table></div>\n</div>\n</section>\n\n<section class="page" id="transactions">\n<div class="panel">\n<div class="mykeys-head">\n<div><h2 style="margin:0" id="txTitle">All transactions</h2><div class="muted" id="txSummary"></div></div>\n<div class="mykeys-actions"><button class="btn" onclick="filterTx(\'\')">Show all</button></div>\n</div>\n<div class="tablewrap"><table><thead><tr><th>Time</th><th>Account</th><th>Type</th><th>Product</th><th>Duration</th><th>Qty</th><th>Amount</th><th>By</th><th>Balance</th></tr></thead>\n<tbody id="txRows"></tbody></table></div>\n</div>\n</section>\n\n<section class="page" id="stock">\n<div class="grid">\n<div class="panel">\n<h2>Add keys to stock</h2>\n<div class="field"><label>Product</label><select id="stockProduct"></select></div>\n<div class="field"><label>Subscription</label><select id="stockDuration"></select></div>\n<div class="field"><label>Keys (one per line)</label><textarea id="stockInput"></textarea></div>\n<button class="btn primary wide" onclick="addStock()">Add to stock</button>\n<div class="stats" style="margin-top:12px">\n<div class="stat"><small>Total</small><strong id="totalStock">0</strong></div>\n<div class="stat"><small>Sold</small><strong id="assignedStock">0</strong></div>\n<div class="stat"><small>Available</small><strong id="availableStock">0</strong></div>\n</div>\n</div>\n<div class="panel"><h2>Stock by product</h2><div class="tablewrap"><table><thead><tr><th>Product</th><th>Duration</th><th>Count</th></tr></thead><tbody id="stockRows"></tbody></table></div></div>\n</div>\n</section>\n\n<section class="page" id="admin">\n<div class="panel"><h2>Products</h2>\n<div class="field"><label>New product name</label><div style="display:flex;gap:8px"><input id="newProdName" style="flex:1" placeholder="Product name"><button class="btn primary" onclick="addProduct()">Add</button></div></div>\n<div class="tablewrap"><table><thead><tr><th>Name (change and press Enter)</th><th></th></tr></thead><tbody id="prodAdminRows"></tbody></table></div>\n</div>\n\n<div class="panel"><h2>Product subscriptions &amp; prices</h2>\n<div class="notice">Every product has its own subscriptions and prices. Pick a product, then add any time (hours, days, months...) with its price. Another product can have different times and different prices.</div>\n<div class="field"><label>Product</label><select id="ppProduct"></select></div>\n<div class="field"><label>Add subscription (time + unit + price)</label>\n<div style="display:flex;gap:8px;flex-wrap:wrap"><input id="newDurAmt" type="number" min="1" max="9999" value="1" style="flex:1;min-width:70px"><select id="newDurUnit" style="flex:1;min-width:90px"></select><select id="ppCurrency" style="flex:0 0 88px"><option value="USD">USD ($)</option><option value="LKR">LKR (Rs)</option></select><input id="ppPrice" type="number" min="0" step="0.01" placeholder="Price" style="flex:1;min-width:90px"></div><div class="muted" id="ppPricePreview" style="margin-top:6px">Fixed rate: $1 = Rs 350</div></div>\n<button class="btn primary wide" onclick="addProductSub()">Add subscription</button>\n<div class="tablewrap" style="margin-top:12px"><table><thead><tr><th>Subscription</th><th>Price ($) - change and press Enter</th><th></th></tr></thead><tbody id="ppRows"></tbody></table></div>\n</div>\n\n<div class="panel hidden" id="resellerDetail"></div>\n<div class="panel"><h2>Accounts</h2>\n<div class="stats">\n<div class="stat"><small>Logins</small><strong id="resellerCount">0</strong></div>\n<div class="stat"><small>Total balance</small><strong id="resellerCoins">$0.00</strong></div>\n<div class="stat"><small>Stock</small><strong id="adminStockCount">0</strong></div>\n</div>\n<div class="tablewrap"><table><thead><tr><th>Username (click to open details)</th><th>Balance</th><th></th></tr></thead><tbody id="resellerRows"></tbody></table></div>\n</div>\n\n<div class="grid">\n<div class="panel"><h2>Create reseller login</h2>\n<div class="field"><label>Username</label><input id="newResellerName"></div>\n<div class="field"><label>Password</label><input id="newResellerPass" type="password"></div>\n<div class="field"><label>Starting balance ($)</label><input id="newResellerCoins" type="number" min="0" step="0.01" value="0"></div>\n<button class="btn primary wide" onclick="createReseller()">Create login</button>\n</div>\n<div class="panel"><h2>Add / remove balance</h2>\n<div class="field"><label>Account</label><select id="coinReseller"></select></div>\n<div class="field"><label>Amount ($)</label><input id="coinAmount" type="number" min="0.01" step="0.01"></div>\n<div class="field"><label>Note (optional)</label><input id="coinNote" placeholder="e.g. Bank transfer"></div>\n<div style="display:flex;gap:8px"><button class="btn primary" style="flex:1" onclick="changeCoins(\'add\')">Add</button><button class="btn danger" style="flex:1" onclick="changeCoins(\'remove\')">Remove</button></div>\n</div>\n</div>\n\n<div class="grid">\n<div class="panel"><h2>Individual pricing</h2>\n<div class="field"><label>Reseller</label><select id="priceReseller"></select></div>\n<div class="field"><label>Product</label><select id="priceProduct"></select></div>\n<div class="field"><label>Subscription</label><select id="priceDurationAdmin"></select></div>\n<div class="field"><label>Product price</label><div style="display:flex;gap:8px"><select id="priceCurrency" style="flex:0 0 100px"><option value="USD">USD ($)</option><option value="LKR">LKR (Rs)</option></select><input id="priceAmount" type="number" min="0" step="0.01" placeholder="Enter price"></div><div class="muted" id="priceAmountPreview" style="margin-top:6px">Fixed rate: $1 = Rs 350</div></div>\n<button class="btn primary wide" onclick="saveIndividualPrice()">Save price</button>\n<div class="notice" id="priceList"></div>\n</div>\n<div class="panel"><h2>Admin account</h2>\n<div class="field"><label>Username</label><input id="accName"></div>\n<div class="field"><label>Current password</label><input id="accCur" type="password"></div>\n<div class="field"><label>New password (optional)</label><input id="accNew" type="password"></div>\n<button class="btn primary wide" onclick="saveAccount()">Save account</button>\n<div class="muted" id="accMsg" style="margin-top:8px"></div>\n</div>\n</div>\n\n<div class="grid">\n<div class="panel"><h2>Create another admin login</h2>\n<div class="field"><label>Admin username</label><input id="newAdminName" maxlength="60"></div>\n<div class="field"><label>Password (at least 6 characters)</label><input id="newAdminPass" type="password"></div>\n<button class="btn primary wide" onclick="createAdmin()">Create admin</button>\n<div class="muted" id="adminCreateMsg" style="margin-top:8px"></div>\n</div>\n<div class="panel"><h2>Wallet and support settings</h2>\n<div class="field"><label>Payment instructions shown to resellers</label><textarea id="adminPaymentInstructions" placeholder="Bank account / eZ Cash details and payment instructions"></textarea></div>\n<div class="field"><label>Support email shown to resellers</label><input id="adminSupportEmail" type="email" placeholder="support@example.com"></div>\n<button class="btn primary wide" onclick="savePortalSettings()">Save settings</button>\n<div class="muted" id="portalSettingsMsg" style="margin-top:8px"></div>\n</div>\n</div>\n<div class="panel"><h2>Admin accounts</h2><div id="adminUsersRows"></div></div>\n</section>\n\n<section class="page" id="backup">\n<div class="panel"><h2>Backup</h2>\n<p class="muted" style="margin:0 0 12px">Download one file with all accounts, passwords, products, prices, stock, keys and transactions.</p>\n<button class="btn primary" onclick="downloadBackup()">Download backup</button>\n</div>\n<div class="panel"><h2>Restore</h2>\n<p class="muted" style="margin:0 0 12px">Choose a backup file. Its accounts, prices, stock and transactions are added back or updated.</p>\n<div class="field"><input type="file" id="restoreFile" accept="application/json,.json"></div>\n<button class="btn primary" onclick="restoreBackup()">Restore backup</button>\n<div class="muted" id="restoreMsg" style="margin-top:10px"></div>\n</div>\n</section>\n\n<section class="page" id="account">\n<div class="panel"><h2>Change my password</h2>\n<div class="field"><label>Current password</label><input id="myCurPass" type="password"></div>\n<div class="field"><label>New password (at least 6 characters)</label><input id="myNewPass" type="password"></div>\n<button class="btn primary wide" onclick="saveMyPassword()">Save password</button>\n<div class="muted" id="myPassMsg" style="margin-top:8px"></div>\n</div>\n</section>\n\n<section class="page" id="topup">\n<div class="panel reseller-only" id="topupRequestPanel">\n<h2>Add money to wallet</h2>\n<div class="notice" id="paymentInstructions">Admin payment instructions will appear here.</div>\n<div class="field"><label>Amount to add</label><input id="topupAmount" type="number" min="1" step="0.01" placeholder="Amount"></div>\n<div class="field"><label>Payment method</label><select id="topupMethod"><option>Bank transfer</option><option>eZ Cash</option><option>mCash</option><option>Other</option></select></div>\n<div class="field"><label>Reference / sender name (optional)</label><input id="topupReference" maxlength="120" placeholder="Reference number or sender name"></div>\n<div class="field"><label>Payment screenshot (required)</label><input id="topupProof" type="file" accept="image/*"></div>\n<button class="btn primary wide" onclick="submitTopup()">Send top-up request</button>\n<p class="muted">Your wallet is credited only after an admin checks the payment screenshot and approves the request.</p>\n</div>\n<div class="panel admin-only" id="topupAdminPanel">\n<h2>Wallet top-up requests</h2><div class="muted" style="margin-bottom:8px">Review the screenshot before approving a request.</div>\n<div id="topupAdminRows"></div>\n</div>\n<div class="panel reseller-only"><h2>My top-up requests</h2><div id="myTopupRows"></div></div>\n</section>\n\n<section class="page" id="support">\n<div class="panel reseller-only">\n<h2>Contact support</h2><div class="muted" id="supportContact"></div>\n<div class="field"><label>Subject</label><input id="ticketSubject" maxlength="100" placeholder="What do you need help with?"></div>\n<div class="field"><label>Category</label><select id="ticketCategory"><option>Payment / Wallet</option><option>Key generation</option><option>Product / Price</option><option>Login issue</option><option>Other</option></select></div>\n<div class="field"><label>Message</label><textarea id="ticketMessage" maxlength="3000" placeholder="Describe the issue"></textarea></div>\n<button class="btn primary" onclick="createTicket()">Send to admin</button>\n</div>\n<div class="panel"><h2 id="supportListTitle">Support messages</h2><div id="supportTicketRows"></div></div>\n</section>\n\n<section class="page" id="downloads">\n<div class="panel admin-only">\n<h2>Add download</h2>\n<div class="field"><label>Product name</label><input id="downloadProduct" maxlength="80" placeholder="Product"></div>\n<div class="field"><label>Download title</label><input id="downloadTitle" maxlength="120" placeholder="File or link name"></div>\n<div class="field"><label>External link (optional)</label><input id="downloadUrl" type="url" placeholder="https://..."></div>\n<div class="field"><label>Upload file (optional, max 8 MB)</label><input id="downloadFile" type="file"></div>\n<div class="muted">Add an external link or upload a file. At least one is required.</div>\n<button class="btn primary wide" onclick="addDownload()">Save download</button>\n</div>\n<div class="panel"><h2>Available downloads</h2><div id="downloadRows"></div></div>\n</section>\n\n<footer>SHADOWXCHEATZZ • RESELLER DASHBOARD</footer>\n</div></div>\n<div class="maint" id="maintScreen"><div class="big">🛠️</div><h1>Under Maintenance</h1><p>The site is being updated. Please wait. This screen will close by itself when maintenance is over.</p><button class="btn" onclick="logout()">Logout</button></div>\n<div class="toast" id="toast"></div>\n\n<script>\nconst $=id=>document.getElementById(id);\nconst SESSION_KEY=\'ffg_session\';\nlet token=\'\', S=null, current=null, txFilter=\'\', purchased=[], expiryTimer=null;\nlet genProd=\'\', genDur=\'\', generating=false, purchasedInfo={product:\'\',duration:\'\'};\nconst money=n=>\'$\'+Number(n||0).toFixed(2);\nconst fmtTime=t=>{try{return new Date(t).toLocaleString()}catch(e){return t}};\nconst UNIT_LABELS={Hour:\'Hour(s)\',Day:\'Day(s)\',Month:\'Month(s)\',Year:\'Year(s)\',Lifetime:\'Lifetime\'};\nconst TYPE_LABELS={purchase:\'Key purchase\',topup:\'Balance added\',deduct:\'Balance removed\'};\nfunction safe(s){return String(s??\'\').replace(/[&<>"\']/g,c=>({\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\',"\'":\'&#39;\'}[c]))}\nfunction toast(s){const t=$(\'toast\');t.textContent=s;t.classList.add(\'show\');clearTimeout(t._h);t._h=setTimeout(()=>t.classList.remove(\'show\'),2600)}\nasync function api(path,body,method){\n  const opts={method:method||(body!==undefined?\'POST\':\'GET\'),headers:{\'Content-Type\':\'application/json\',\'X-Token\':token}};\n  if(body!==undefined)opts.body=JSON.stringify(body);\n  let r;try{r=await fetch(path,opts)}catch(e){return {ok:false,status:0,data:{error:\'Network error. Try again.\'}}}\n  let data={};try{data=await r.json()}catch(e){}\n  return {ok:r.ok,status:r.status,data};\n}\nasync function apiForm(path,form,method=\'POST\'){\n  let r;try{r=await fetch(path,{method,headers:{\'X-Token\':token},body:form})}catch(e){return {ok:false,status:0,data:{error:\'Network error. Try again.\'}}}\n  let data={};try{data=await r.json()}catch(e){}\n  return {ok:r.ok,status:r.status,data};\n}\nfunction copyTextValue(value){\n  const done=()=>toast(\'Copied to clipboard.\');\n  if(navigator.clipboard&&window.isSecureContext)return navigator.clipboard.writeText(value).then(done).catch(()=>manualCopy(value));\n  manualCopy(value);\n}\nfunction manualCopy(value){\n  try{const a=document.createElement(\'textarea\');a.value=value;a.style.position=\'fixed\';a.style.opacity=\'0\';document.body.appendChild(a);a.select();const ok=document.execCommand(\'copy\');a.remove();toast(ok?\'Copied to clipboard.\':\'Copy unavailable. Select and copy manually.\')}\n  catch(e){toast(\'Copy unavailable. Select and copy manually.\')}\n}\n\n/* session: stays logged in for 2 hours */\nfunction saveSession(t,role,name,seconds){\n  localStorage.setItem(SESSION_KEY,JSON.stringify({token:t,role,name,expires:Date.now()+seconds*1000}));\n}\nfunction loadSession(){\n  try{const s=JSON.parse(localStorage.getItem(SESSION_KEY)||\'null\');if(!s||Date.now()>s.expires){localStorage.removeItem(SESSION_KEY);return null}return s}catch(e){return null}\n}\nfunction clearSession(){localStorage.removeItem(SESSION_KEY);clearTimeout(expiryTimer)}\nfunction armExpiry(expires){\n  clearTimeout(expiryTimer);\n  expiryTimer=setTimeout(()=>{toast(\'Your session ended. Please sign in again.\');logout()},Math.max(0,expires-Date.now()));\n}\nfunction showLogin(){\n  $(\'maintScreen\').classList.remove(\'show\');\n  $(\'app\').style.display=\'none\';$(\'app\').classList.remove(\'entering\');\n  const ls=$(\'loginScreen\');ls.classList.remove(\'leaving\');ls.style.display=\'grid\';\n}\nfunction enterApp(animate){\n  const ls=$(\'loginScreen\');\n  const show=()=>{\n    ls.style.display=\'none\';ls.classList.remove(\'leaving\');\n    const app=$(\'app\');app.style.display=\'block\';\n    if(animate){app.classList.add(\'entering\');setTimeout(()=>app.classList.remove(\'entering\'),600)}\n    document.querySelectorAll(\'.admin-only\').forEach(x=>x.style.display=current.role===\'admin\'?\'\':\'none\');\n    document.querySelectorAll(\'.reseller-only\').forEach(x=>x.style.display=current.role===\'reseller\'?\'\':\'none\');\n    $(\'myKeysSettingsBtn\').style.display=\'\';\n    showPage(\'generator\');\n  };\n  if(animate&&ls.style.display!==\'none\'){ls.classList.add(\'leaving\');setTimeout(show,340)}else show();\n}\nasync function logout(){\n  if(token)await api(\'/api/logout\',{});\n  token=\'\';current=null;S=null;purchased=[];txFilter=\'\';\n  clearSession();$(\'myKeysMenu\').classList.remove(\'open\');\n  showLogin();\n}\nfunction toggleSettingsMenu(force){\n  const menu=$(\'settingsMenu\'),backdrop=$(\'settingsBackdrop\');\n  const open=typeof force===\'boolean\'?force:!menu.classList.contains(\'open\');\n  menu.classList.toggle(\'open\',open);backdrop.classList.toggle(\'open\',open);\n  document.body.style.overflow=open?\'hidden\':\'\';\n}\nfunction showPage(id){\n  document.querySelectorAll(\'#nav button[data-page]\').forEach(b=>b.classList.toggle(\'active\',b.dataset.page===id));\n  document.querySelectorAll(\'#settingsMenu button[data-page]\').forEach(b=>b.classList.toggle(\'active\',b.dataset.page===id));\n  document.querySelectorAll(\'.page\').forEach(p=>p.classList.toggle(\'active\',p.id===id));\n  toggleSettingsMenu(false);\n  if(id===\'transactions\'&&!txFilter)renderTx();\n  if(id===\'topup\')renderTopups();\n  if(id===\'support\')renderSupport();\n  if(id===\'downloads\')renderDownloads();\n}\ndocument.querySelectorAll(\'#nav button[data-page],#settingsMenu button[data-page]\').forEach(b=>b.addEventListener(\'click\',()=>showPage(b.dataset.page)));\n\n$(\'loginForm\').addEventListener(\'submit\',async e=>{\n  e.preventDefault();\n  const button=$(\'loginSubmit\'),loader=$(\'loginLoading\');\n  button.disabled=true;button.textContent=\'SIGNING IN...\';loader.classList.add(\'show\');\n  try{\n    const r=await api(\'/api/login\',{name:$(\'loginName\').value.trim(),pass:$(\'loginPass\').value});\n    if(!r.ok){toast(r.data.error||\'Incorrect username or password.\');return;}\n    token=r.data.token;current={role:r.data.role,name:r.data.name};\n    saveSession(token,current.role,current.name,r.data.expiresIn||7200);\n    armExpiry(Date.now()+(r.data.expiresIn||7200)*1000);\n    $(\'loginPass\').value=\'\';\n    if(await refresh(false))enterApp(true);\n    else toast(\'Could not open the dashboard. Please try again.\');\n  }catch(err){console.error(err);toast(\'Could not sign in. Please try again.\')}\n  finally{if($(\'loginScreen\').style.display!==\'none\'){button.disabled=false;button.textContent=\'SIGN IN →\';loader.classList.remove(\'show\')}}\n});\n$(\'loginPass\').addEventListener(\'keydown\',e=>{});\n\nasync function refresh(silent){\n  const r=await api(\'/api/state\');\n  if(r.status===401){if(!silent)toast(\'Your session ended. Please sign in again.\');if(!silent||!token)return false;clearSession();showLogin();return false}\n  if(!r.ok){if(!silent)toast(r.data.error||\'Could not load data.\');return false}\n  S=r.data;current={role:S.role,name:S.name};\n  try{render()}catch(err){console.error(\'render\',err)}\n  return true;\n}\n\n/* product + price helpers */\nfunction priceFor(prices,product,duration){\n  const v=(prices||{})[product+\'|\'+duration];\n  if(v!==undefined)return Number(v);\n  const p=(S&&S.productPrices||[]).find(x=>x.product===product&&x.duration===duration);\n  return p?Number(p.price):null;\n}\nconst USD_LKR_RATE=350;\nconst toUsd=(amount,currency)=>Number(amount||0)/(currency===\'LKR\'?USD_LKR_RATE:1);\nconst pricePair=v=>\'$\'+Number(v||0).toFixed(2)+\' · Rs \'+(Number(v||0)*USD_LKR_RATE).toLocaleString(\'en-LK\',{maximumFractionDigits:2});\nconst fmtPrice=v=>v===null||v===undefined?\'Not set\':pricePair(v);\nfunction updatePricePreview(inputId,currencyId,previewId){const amount=Number($(inputId).value||0),currency=$(currencyId).value,usd=toUsd(amount,currency);$(previewId).textContent=currency===\'LKR\'?\'≈ $\'+usd.toFixed(2)+\' · Rs \'+amount.toLocaleString(\'en-LK\'):\'$\'+amount.toFixed(2)+\' = Rs \'+(amount*USD_LKR_RATE).toLocaleString(\'en-LK\',{maximumFractionDigits:2});}\n$(\'ppPrice\').addEventListener(\'input\',()=>updatePricePreview(\'ppPrice\',\'ppCurrency\',\'ppPricePreview\'));$(\'ppCurrency\').addEventListener(\'change\',()=>updatePricePreview(\'ppPrice\',\'ppCurrency\',\'ppPricePreview\'));\n$(\'priceAmount\').addEventListener(\'input\',()=>updatePricePreview(\'priceAmount\',\'priceCurrency\',\'priceAmountPreview\'));$(\'priceCurrency\').addEventListener(\'change\',()=>updatePricePreview(\'priceAmount\',\'priceCurrency\',\'priceAmountPreview\'));\nfunction subsFor(product,prices){\n  const set=new Set((S.productSubs||{})[product]||[]);\n  Object.keys(prices||{}).forEach(k=>{if(k.startsWith(product+\'|\'))set.add(k.slice(product.length+1))});\n  return S.durations.filter(d=>set.has(d));\n}\nfunction fillDur(id,labels){\n  const el=$(id),v=el.value;\n  el.innerHTML=labels.length?labels.map(d=>\'<option value="\'+safe(d)+\'">\'+safe(d)+\'</option>\').join(\'\'):\'<option value="">No subscription</option>\';\n  if(labels.includes(v))el.value=v;\n}\nfunction refreshDurSelects(){\n  fillDur(\'stockDuration\',subsFor($(\'stockProduct\').value,null));\n  fillDur(\'priceDurationAdmin\',subsFor($(\'priceProduct\').value,null));\n}\nfunction fillSelects(){\n  const prodOpts=S.products.map(p=>\'<option value="\'+safe(p)+\'">\'+safe(p)+\'</option>\').join(\'\');\n  [\'stockProduct\',\'priceProduct\'].forEach(id=>{const el=$(id),v=el.value;el.innerHTML=prodOpts;if(S.products.includes(v))el.value=v});\n  refreshDurSelects();\n  syncCombos();\n  const un=$(\'newDurUnit\'),uv=un.value;\n  un.innerHTML=(S.units||[]).map(u=>\'<option value="\'+u+\'">\'+UNIT_LABELS[u]+\'</option>\').join(\'\');\n  un.value=uv||\'Day\';\n}\nfunction updatePrice(){\n  if(!S||generating)return;\n  const btn=$(\'genBtn\');\n  const price=(genProd&&genDur)?priceFor(S.prices,genProd,genDur):null;\n  const qty=Math.max(1,Math.min(20,Number($(\'quantity\').value)||1));\n  if(price===null){$(\'totalSmall\').textContent=\'—\';btn.disabled=true;return}\n  btn.disabled=false;\n  $(\'totalSmall\').textContent=money(price*qty);\n}\n/* searchable boxes: tap, search, pick */\nfunction makeCombo(boxId,listId,getOpts,onPick){\n  const box=$(boxId),list=$(listId);let timer;\n  const draw=f=>{\n    const q=(f||\'\').trim().toLowerCase(),all=getOpts();\n    const m=all.filter(o=>o.toLowerCase().includes(q));\n    list.innerHTML=m.length?m.map(o=>\'<div class="combo-item" data-v="\'+safe(o)+\'">\'+safe(o)+\'</div>\').join(\'\'):\'<div class="combo-empty">\'+(all.length?\'No match\':\'Nothing available\')+\'</div>\';\n  };\n  const open=()=>{if(box.disabled)return;draw(\'\');list.classList.add(\'open\')};\n  const close=()=>list.classList.remove(\'open\');\n  box.addEventListener(\'focus\',()=>{clearTimeout(timer);box.select();open()});\n  box.addEventListener(\'click\',()=>{if(!list.classList.contains(\'open\'))open()});\n  box.addEventListener(\'input\',()=>{draw(box.value);list.classList.add(\'open\')});\n  box.addEventListener(\'blur\',()=>{timer=setTimeout(()=>{close();box.value=box._v||\'\'},200)});\n  list.addEventListener(\'mousedown\',e=>e.preventDefault());\n  list.addEventListener(\'click\',e=>{\n    const it=e.target.closest(\'.combo-item\');if(!it)return;\n    box._v=it.dataset.v;box.value=it.dataset.v;close();box.blur();onPick(it.dataset.v);\n  });\n  return {set(v){if(document.activeElement===box)return;box._v=v||\'\';box.value=v||\'\'}};\n}\nconst prodCombo=makeCombo(\'productBox\',\'productList\',()=>S?S.products:[],v=>{genProd=v;genDur=\'\';syncCombos();updatePrice()});\nconst durCombo=makeCombo(\'durationBox\',\'durationList\',()=>(S&&genProd)?subsFor(genProd,S.prices):[],v=>{genDur=v;updatePrice()});\nfunction syncCombos(){\n  if(!S)return;\n  if(genProd&&!S.products.includes(genProd))genProd=\'\';\n  if(genDur&&!subsFor(genProd,S.prices).includes(genDur))genDur=\'\';\n  prodCombo.set(genProd);durCombo.set(genDur);\n  $(\'durationBox\').disabled=!genProd;\n  $(\'durationBox\').placeholder=genProd?\'Select subscription\':\'Select product first\';\n}\n$(\'quantity\').addEventListener(\'input\',updatePrice);\n$(\'quantity\').addEventListener(\'change\',updatePrice);\n$(\'stockProduct\').addEventListener(\'change\',refreshDurSelects);\n$(\'priceProduct\').addEventListener(\'change\',refreshDurSelects);\n\nasync function assignKeys(){\n  if(generating)return;\n  if(!genProd||!genDur)return toast(\'Select product and subscription first.\');\n  const qty=Math.max(1,Math.min(20,Number($(\'quantity\').value)||1));\n  const product=genProd,duration=genDur,btn=$(\'genBtn\');\n  generating=true;btn.disabled=true;$(\'genMsg\').style.display=\'none\';\n  for(let s=5;s>0;s--){btn.textContent=\'Generating... \'+s+\'s\';await new Promise(r=>setTimeout(r,1000))}\n  const r=await api(\'/api/assign\',{product,duration,qty});\n  generating=false;btn.textContent=\'Generate Key\';\n  if(!r.ok){toast(r.data.error||\'Could not generate keys.\');await refresh(false);updatePrice();return}\n  purchased=r.data.keys;purchasedInfo={product,duration};\n  $(\'genMsg\').style.display=\'block\';\n  $(\'genMsg\').textContent=purchased.length+\' key(s) generated. Paid \'+money(r.data.total)+\'. Balance: \'+money(r.data.balance)+\'.\';\n  toast(purchased.length+\' key(s) generated.\');\n  await refresh(false);\n  renderPurchased();\n}\nfunction renderPurchased(){\n  const panel=$(\'purchasedPanel\');\n  if(!purchased.length){panel.classList.add(\'hidden\');return}\n  panel.classList.remove(\'hidden\');\n  const product=purchasedInfo.product,duration=purchasedInfo.duration;\n  $(\'purchasedList\').innerHTML=purchased.map((k,i)=>\'<div class="keyrow"><div><div class="pn">\'+safe(product)+\' · \'+safe(duration)+\'</div><div class="mono">\'+safe(k)+\'</div></div><button class="btn" data-pcopy="\'+i+\'">Copy</button></div>\').join(\'\');\n}\n$(\'purchasedList\').addEventListener(\'click\',e=>{const i=e.target.dataset.pcopy;if(i!==undefined)copyTextValue(purchased[+i])});\nfunction copyPurchased(){if(!purchased.length)return toast(\'No keys yet.\');copyTextValue(purchased.join(\'\\n\'))}\n\n/* my keys */\nfunction toggleMyKeysMenu(force){\n  const menu=$(\'myKeysMenu\');\n  const open=typeof force===\'boolean\'?force:!menu.classList.contains(\'open\');\n  if(open)renderMyKeysDropdown();\n  menu.classList.toggle(\'open\',open);\n}\nfunction renderMyKeysDropdown(){\n  const list=$(\'myKeysDropdownList\'),keys=(S&&S.myKeys)||[];\n  if(!keys.length){list.innerHTML=\'<div class="mykeys-empty">You have not bought any keys yet.</div>\';return}\n  list.innerHTML=keys.map((x,i)=>\'<div class="keyrow"><div><div class="pn">\'+safe(x.product)+\' · \'+safe(x.duration)+\'</div><div class="mono">\'+safe(x.key)+\'</div></div><button class="btn" data-mcopy="\'+i+\'">Copy</button></div>\').join(\'\');\n}\n$(\'myKeysDropdownList\').addEventListener(\'click\',e=>{const i=e.target.dataset.mcopy;if(i!==undefined)copyTextValue(S.myKeys[+i].key)});\nfunction copyAllMyKeys(){const keys=(S&&S.myKeys)||[];if(!keys.length)return toast(\'No keys yet.\');copyTextValue(keys.map(x=>x.key).join(\'\\n\'))}\n\nfunction renderKeysPage(){\n  const isAdmin=S.role===\'admin\';\n  const rows=isAdmin?S.allKeys:S.myKeys;\n  $(\'keysTitle\').textContent=isAdmin?\'All sold keys\':\'My Keys\';\n  $(\'myKeys\').innerHTML=rows.length\n    ?rows.map((x,i)=>\'<tr><td>\'+safe(x.product)+\'</td><td>\'+safe(x.duration)+\'</td><td class="mono">\'+safe(x.key)+\'</td><td>\'+safe(x.owner||\'-\')+\'</td><td>\'+safe(x.date||\'\')+\'</td><td><button class="btn" data-kcopy="\'+i+\'">Copy</button></td></tr>\').join(\'\')\n    :\'<tr><td colspan="6" class="empty">No keys yet.</td></tr>\';\n  $(\'myKeys\').dataset.src=isAdmin?\'all\':\'mine\';\n}\n$(\'myKeys\').addEventListener(\'click\',e=>{const i=e.target.dataset.kcopy;if(i===undefined)return;const rows=$(\'myKeys\').dataset.src===\'all\'?S.allKeys:S.myKeys;copyTextValue(rows[+i].key)});\nfunction copyAllKeysPage(){const rows=$(\'myKeys\').dataset.src===\'all\'?S.allKeys:S.myKeys;if(!rows.length)return toast(\'No keys yet.\');copyTextValue(rows.map(x=>x.key).join(\'\\n\'))}\n\n/* transactions (admin) */\nfunction filterTx(name){txFilter=name||\'\';renderTx();if(name)showPage(\'transactions\')}\nfunction renderTx(){\n  if(!S||S.role!==\'admin\')return;\n  const all=S.transactions||[];\n  const rows=txFilter?all.filter(t=>t.user===txFilter):all;\n  $(\'txTitle\').textContent=txFilter?\'Transactions of \'+txFilter:\'All transactions\';\n  if(txFilter){\n    const added=rows.filter(t=>t.kind===\'topup\').reduce((a,t)=>a+t.amount,0);\n    const removed=rows.filter(t=>t.kind===\'deduct\').reduce((a,t)=>a-t.amount,0);\n    const spent=rows.filter(t=>t.kind===\'purchase\').reduce((a,t)=>a-t.amount,0);\n    const acc=(S.resellers||[]).find(x=>x.name===txFilter);\n    const bal=acc?acc.balance:(txFilter===S.name?S.balance:0);\n    $(\'txSummary\').textContent=\'Current balance \'+money(bal)+\' · Added \'+money(added)+\' · Removed \'+money(removed)+\' · Spent \'+money(spent);\n  }else $(\'txSummary\').textContent=all.length+\' transaction(s)\';\n  $(\'txRows\').innerHTML=rows.length?rows.map(t=>{\n    const what=t.kind===\'purchase\'?safe(t.product)+(t.qty?\' × \'+t.qty:\'\'):safe(t.note||\'\');\n    const cls=t.amount<0?\'neg\':\'pos\';\n    return \'<tr><td>\'+safe(fmtTime(t.time))+\'</td><td><span class="link" data-txuser="\'+safe(t.user)+\'">\'+safe(t.user)+\'</span></td>\'+\n      \'<td>\'+safe(TYPE_LABELS[t.kind]||t.kind)+\'</td><td>\'+what+\'</td><td>\'+safe(t.duration||\'\')+\'</td><td>\'+(t.qty||\'\')+\'</td>\'+\n      \'<td class="\'+cls+\'">\'+(t.amount<0?\'−\':\'+\')+money(Math.abs(t.amount))+\'</td><td>\'+safe(t.by)+\'</td><td>\'+money(t.balance)+\'</td></tr>\';\n  }).join(\'\'):\'<tr><td colspan="9" class="empty">No transactions.</td></tr>\';\n}\n$(\'txRows\').addEventListener(\'click\',e=>{const u=e.target.dataset.txuser;if(u)filterTx(u)});\nfunction renderMyTx(){}\n\n/* stock (admin) */\nasync function addStock(){\n  const keys=$(\'stockInput\').value.split(/\\r?\\n/).map(x=>x.trim()).filter(Boolean);\n  const r=await api(\'/api/stock\',{product:$(\'stockProduct\').value,duration:$(\'stockDuration\').value,keys});\n  if(!r.ok)return toast(r.data.error||\'Could not add keys.\');\n  $(\'stockInput\').value=\'\';toast(r.data.added+\' key(s) added.\');await refresh(false);\n}\nfunction renderStock(){\n  $(\'totalStock\').textContent=S.inventoryTotal+S.assignedTotal;\n  $(\'assignedStock\').textContent=S.assignedTotal;\n  $(\'availableStock\').textContent=S.inventoryTotal;\n  $(\'stockRows\').innerHTML=S.inventory.length\n    ?S.inventory.map(g=>\'<tr><td>\'+safe(g.product)+\'</td><td>\'+safe(g.duration)+\'</td><td>\'+g.count+\'</td></tr>\').join(\'\')\n    :\'<tr><td colspan="3" class="empty">No stock yet.</td></tr>\';\n}\n\n/* accounts + balances (admin) */\nasync function createReseller(){\n  const name=$(\'newResellerName\').value.trim();\n  const r=await api(\'/api/resellers\',{name,pass:$(\'newResellerPass\').value,coins:$(\'newResellerCoins\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not create login.\');\n  $(\'newResellerName\').value=\'\';$(\'newResellerPass\').value=\'\';$(\'newResellerCoins\').value=\'0\';\n  toast(\'Login created: \'+name);await refresh(false);\n}\nasync function changeCoins(mode){\n  const r=await api(\'/api/coins\',{reseller:$(\'coinReseller\').value,amount:$(\'coinAmount\').value,mode,note:$(\'coinNote\').value});\n  if(!r.ok)return toast(r.data.error||\'Could not update balance.\');\n  $(\'coinAmount\').value=\'\';$(\'coinNote\').value=\'\';toast(\'Balance updated.\');await refresh(false);\n}\nfunction deleteResellerByIndex(i){const x=S.resellers[i];if(x)deleteReseller(x.name)}\nasync function deleteReseller(name){\n  if(!confirm(\'Delete reseller \'+name+\'?\'))return;\n  const r=await api(\'/api/resellers/\'+encodeURIComponent(name),undefined,\'DELETE\');\n  if(!r.ok)return toast(r.data.error||\'Could not delete.\');\n  toast(\'Reseller deleted.\');await refresh(false);\n}\n$(\'resellerRows\').addEventListener(\'click\',e=>{\n  const u=e.target.dataset.rname;if(u)return openReseller(u);\n  const i=e.target.dataset.del;if(i!==undefined)deleteResellerByIndex(+i);\n});\nfunction renderAccounts(){\n  $(\'resellerCount\').textContent=S.resellers.length;\n  $(\'resellerCoins\').textContent=money(S.resellers.reduce((a,x)=>a+(Number(x.balance)||0),0));\n  $(\'adminStockCount\').textContent=S.inventoryTotal;\n  $(\'resellerRows\').innerHTML=S.resellers.length\n    ?S.resellers.map((x,i)=>\'<tr><td><span class="link" data-rname="\'+safe(x.name)+\'">\'+safe(x.name)+\'</span></td><td>\'+money(x.balance)+\'</td><td><button class="btn danger" data-del="\'+i+\'">Delete</button></td></tr>\').join(\'\')\n    :\'<tr><td colspan="3" class="empty">No reseller logins yet.</td></tr>\';\n  const accounts=[S.name].concat(S.resellers.map(x=>x.name));\n  const opts=accounts.map(n=>\'<option value="\'+safe(n)+\'">\'+safe(n)+(n===S.name?\' (admin)\':\'\')+\'</option>\').join(\'\');\n  const old=$(\'coinReseller\').value;$(\'coinReseller\').innerHTML=opts;if(accounts.includes(old))$(\'coinReseller\').value=old;\n  const oldP=$(\'priceReseller\').value;\n  $(\'priceReseller\').innerHTML=S.resellers.map(x=>\'<option value="\'+safe(x.name)+\'">\'+safe(x.name)+\'</option>\').join(\'\');\n  if(S.resellers.some(x=>x.name===oldP))$(\'priceReseller\').value=oldP;\n  renderPriceList();\n  renderResellerDetail();\n}\nlet selectedReseller=\'\';\nfunction openReseller(name){selectedReseller=name;renderResellerDetail();$(\'resellerDetail\').scrollIntoView({behavior:\'smooth\',block:\'start\'})}\nfunction closeReseller(){selectedReseller=\'\';renderResellerDetail()}\nlet detailKeys=[];\nfunction renderResellerDetail(){\n  const box=$(\'resellerDetail\');\n  const r=(S.resellers||[]).find(x=>x.name===selectedReseller);\n  if(!r){box.classList.add(\'hidden\');box.innerHTML=\'\';return}\n  detailKeys=S.allKeys.filter(k=>k.owner===r.name);\n  const txs=S.transactions.filter(t=>t.user===r.name);\n  const custom=Object.keys(r.prices||{});\n  box.classList.remove(\'hidden\');\n  box.innerHTML=\'<div class="mykeys-head"><h2 style="margin:0">Account: \'+safe(r.name)+\'</h2><button class="btn" data-rclose="1">Close</button></div>\'+\n    \'<div class="stats" style="margin-top:12px">\'+\n    \'<div class="stat"><small>Username</small><strong style="font-size:15px">\'+safe(r.name)+\'</strong></div>\'+\n    \'<div class="stat"><small>Password</small><strong class="mono" style="font-size:15px">\'+safe(r.password||\'—\')+\'</strong></div>\'+\n    \'<div class="stat"><small>Wallet</small><strong>\'+money(r.balance)+\'</strong></div>\'+\n    \'<div class="stat"><small>Keys bought</small><strong>\'+detailKeys.length+\'</strong></div></div>\'+\n    \'<h2>Keys bought</h2><div class="tablewrap"><table><thead><tr><th>Product</th><th>Duration</th><th>Key</th><th>Date</th><th></th></tr></thead><tbody>\'+\n    (detailKeys.length?detailKeys.map((k,i)=>\'<tr><td>\'+safe(k.product)+\'</td><td>\'+safe(k.duration)+\'</td><td class="mono">\'+safe(k.key)+\'</td><td>\'+safe(k.date||\'\')+\'</td><td><button class="btn" data-rkey="\'+i+\'">Copy</button></td></tr>\').join(\'\'):\'<tr><td colspan="5" class="empty">No keys bought yet.</td></tr>\')+\n    \'</tbody></table></div>\'+\n    \'<h2 style="margin-top:14px">Transactions</h2><div class="tablewrap"><table><thead><tr><th>Time</th><th>Type</th><th>Product</th><th>Duration</th><th>Qty</th><th>Amount</th><th>By</th><th>Balance</th></tr></thead><tbody>\'+\n    (txs.length?txs.map(t=>\'<tr><td>\'+safe(fmtTime(t.time))+\'</td><td>\'+safe(TYPE_LABELS[t.kind]||t.kind)+\'</td><td>\'+safe(t.product||(t.note||\'\'))+\'</td><td>\'+safe(t.duration||\'\')+\'</td><td>\'+(t.qty||\'\')+\'</td><td class="\'+(t.amount<0?\'neg\':\'pos\')+\'">\'+(t.amount<0?\'−\':\'+\')+money(Math.abs(t.amount))+\'</td><td>\'+safe(t.by)+\'</td><td>\'+money(t.balance)+\'</td></tr>\').join(\'\'):\'<tr><td colspan="8" class="empty">No transactions yet.</td></tr>\')+\n    \'</tbody></table></div>\'+\n    \'<h2 style="margin-top:14px">Custom prices</h2><div class="notice">\'+(custom.length?custom.map(k=>{const [p,d]=k.split(\'|\');return safe(p)+\' · \'+safe(d)+\': \'+money(r.prices[k])}).join(\'<br>\'):\'None. Product prices apply.\')+\'</div>\';\n}\n$(\'resellerDetail\').addEventListener(\'click\',e=>{\n  if(e.target.dataset.rclose){return closeReseller()}\n  const i=e.target.dataset.rkey;if(i!==undefined)copyTextValue(detailKeys[+i].key);\n});\nfunction renderPriceList(){\n  const r=(S.resellers||[]).find(x=>x.name===$(\'priceReseller\').value),el=$(\'priceList\');\n  if(!r){el.textContent=\'Select a reseller to see their prices.\';return}\n  el.innerHTML=\'<b>\'+safe(r.name)+\'</b><br>\'+S.products.map(p=>{\n    const subs=subsFor(p,r.prices);\n    return \'<div style="margin-top:8px"><b>\'+safe(p)+\'</b><br>\'+(subs.length?subs.map(d=>safe(d)+\': \'+fmtPrice(priceFor(r.prices,p,d))+(r.prices[p+\'|\'+d]!==undefined?\' (custom)\':\'\')).join(\' · \'):\'No subscriptions\')+\'</div>\';\n  }).join(\'\');\n}\n$(\'priceReseller\').addEventListener(\'change\',renderPriceList);\nasync function saveIndividualPrice(){\n  const reseller=$(\'priceReseller\').value;\n  const amount=toUsd($(\'priceAmount\').value,$(\'priceCurrency\').value);\n  const r=await api(\'/api/prices\',{reseller,product:$(\'priceProduct\').value,duration:$(\'priceDurationAdmin\').value,amount});\n  if(!r.ok)return toast(r.data.error||\'Could not save price.\');\n  toast(\'Price saved for \'+reseller);await refresh(false);\n}\nasync function saveAccount(){\n  const r=await api(\'/api/account\',{currentPass:$(\'accCur\').value,newName:$(\'accName\').value.trim(),newPass:$(\'accNew\').value});\n  if(!r.ok)return $(\'accMsg\').textContent=r.data.error||\'Could not save.\';\n  current.name=r.data.name;$(\'accCur\').value=\'\';$(\'accNew\').value=\'\';\n  $(\'accMsg\').textContent=\'Saved.\';toast(\'Account updated.\');await refresh(false);\n}\n\n/* catalog (admin): products and their own subscriptions + prices */\nfunction renderCatalog(){\n  $(\'prodAdminRows\').innerHTML=S.products.map(p=>\'<tr><td><input value="\'+safe(p)+\'" data-pren="\'+safe(p)+\'"></td><td><button class="btn danger" data-pdel="\'+safe(p)+\'">Delete</button></td></tr>\').join(\'\')||\'<tr><td colspan="2" class="empty">No products yet.</td></tr>\';\n  const el=$(\'ppProduct\'),v=el.value;\n  el.innerHTML=S.products.map(x=>\'<option value="\'+safe(x)+\'">\'+safe(x)+\'</option>\').join(\'\');\n  if(S.products.includes(v))el.value=v;\n  renderProductSubs();\n}\nfunction renderProductSubs(){\n  const p=$(\'ppProduct\').value;\n  const rows=(S.productPrices||[]).filter(x=>x.product===p).sort((a,b)=>S.durations.indexOf(a.duration)-S.durations.indexOf(b.duration));\n  $(\'ppRows\').innerHTML=rows.length\n    ?rows.map(x=>\'<tr><td>\'+safe(x.duration)+\'</td><td><input type="number" min="0" step="0.01" value="\'+Number(x.price)+\'" data-ppedit="\'+safe(x.duration)+\'" style="width:110px"></td><td><button class="btn danger" data-ppdel="\'+safe(x.duration)+\'">Delete</button></td></tr>\').join(\'\')\n    :\'<tr><td colspan="3" class="empty">No subscriptions for this product yet. Add one above.</td></tr>\';\n}\n$(\'ppProduct\').addEventListener(\'change\',renderProductSubs);\nasync function addProductSub(){\n  const product=$(\'ppProduct\').value;\n  if(!product)return toast(\'Add a product first.\');\n  const price=toUsd($(\'ppPrice\').value,$(\'ppCurrency\').value);\n  const r=await api(\'/api/product-subs\',{product,amount:$(\'newDurAmt\').value,unit:$(\'newDurUnit\').value,price});\n  if(!r.ok)return toast(r.data.error||\'Could not add subscription.\');\n  $(\'ppPrice\').value=\'\';toast(\'Subscription added to \'+product+\'.\');await refresh(false);\n}\n$(\'ppRows\').addEventListener(\'change\',async e=>{\n  const dur=e.target.dataset.ppedit;if(!dur)return;\n  const r=await api(\'/api/product-prices\',{product:$(\'ppProduct\').value,duration:dur,price:e.target.value});\n  toast(r.ok?\'Price saved.\':(r.data.error||\'Could not save price.\'));await refresh(false);\n});\n$(\'ppRows\').addEventListener(\'click\',async e=>{\n  const dur=e.target.dataset.ppdel;if(!dur)return;\n  if(!confirm(\'Delete "\'+dur+\'" from this product?\'))return;\n  const r=await api(\'/api/product-prices\',{product:$(\'ppProduct\').value,duration:dur},\'DELETE\');\n  toast(r.ok?\'Subscription removed.\':(r.data.error||\'Could not remove.\'));await refresh(false);\n});\nasync function addProduct(){\n  const r=await api(\'/api/products\',{name:$(\'newProdName\').value.trim()});\n  if(!r.ok)return toast(r.data.error||\'Could not add product.\');\n  $(\'newProdName\').value=\'\';toast(\'Product added.\');await refresh(false);\n}\n$(\'prodAdminRows\').addEventListener(\'change\',async e=>{\n  const old=e.target.dataset.pren;if(!old)return;\n  const r=await api(\'/api/products/\'+encodeURIComponent(old),{name:e.target.value.trim()},\'PUT\');\n  if(!r.ok)toast(r.data.error||\'Could not rename.\');else toast(\'Product renamed.\');\n  await refresh(false);\n});\n$(\'prodAdminRows\').addEventListener(\'click\',async e=>{\n  const name=e.target.dataset.pdel;if(!name)return;\n  if(!confirm(\'Delete product "\'+name+\'"? Its keys in stock will be removed.\'))return;\n  const r=await api(\'/api/products/\'+encodeURIComponent(name),undefined,\'DELETE\');\n  if(!r.ok)return toast(r.data.error||\'Could not delete.\');\n  toast(\'Product deleted.\');await refresh(false);\n});\n/* maintenance */\nfunction renderMaint(){\n  const on=!!S.maintenance,isAdmin=S.role===\'admin\';\n  $(\'maintScreen\').classList.toggle(\'show\',on&&!isAdmin);\n  $(\'maintSwitch\').classList.toggle(\'on\',on);\n  $(\'maintState\').textContent=on?\'ON\':\'OFF\';\n  if(on&&!isAdmin)toggleMyKeysMenu(false);\n}\nasync function toggleMaintenance(){\n  const r=await api(\'/api/maintenance\',{on:!S.maintenance});\n  if(!r.ok)return toast(r.data.error||\'Could not change maintenance.\');\n  toast(\'Maintenance \'+(r.data.maintenance?\'ON\':\'OFF\'));await refresh(false);\n}\nsetInterval(async()=>{\n  if(!token||!current||!S||document.hidden)return;\n  try{\n    if(current.role!==\'admin\'){\n      const r=await fetch(\'/api/status\');const d=await r.json();\n      if(!!d.maintenance!==!!S.maintenance){await refresh(true);return}\n    }\n    const page=document.querySelector(\'.page.active\');\n    if(page&&(page.id===\'support\'||page.id===\'topup\'))await refresh(true);\n  }catch(e){}\n},10000);\n\n/* render everything for current data */\nfunction render(){\n  if(!S||!current)return;\n  renderMaint();\n  fillSelects();\n  const isAdmin=S.role===\'admin\';\n  $(\'balance\').textContent=money(S.balance);\n  $(\'myKeysSettingsBtn\').style.display=\'\';\n  document.querySelectorAll(\'.admin-only\').forEach(x=>x.style.display=isAdmin?\'\':\'none\');\n  $(\'priceAmount\').placeholder=\'Price\';\n  renderKeysPage();\n  renderMyKeysDropdown();\n  updatePrice();\n  renderPurchased();\n  document.querySelectorAll(\'.reseller-only\').forEach(x=>x.style.display=isAdmin?\'none\':\'\');\n  if(isAdmin){renderStock();renderAccounts();renderCatalog();renderTx();renderAdminPortal()}\n  renderTopups();renderSupport();renderDownloads();\n}\n\n/* wallet top-ups */\nasync function submitTopup(){\n  const file=$(\'topupProof\').files[0];\n  const amount=Number($(\'topupAmount\').value||0);\n  if(!(amount>0))return toast(\'Enter a valid amount.\');\n  if(!file)return toast(\'Attach the payment screenshot.\');\n  if(!file.type.startsWith(\'image/\'))return toast(\'The proof must be an image.\');\n  if(file.size>5*1024*1024)return toast(\'Screenshot must be 5 MB or smaller.\');\n  const fd=new FormData();fd.append(\'amount\',String(amount));fd.append(\'method\',$(\'topupMethod\').value);\n  fd.append(\'reference\',$(\'topupReference\').value);fd.append(\'proof\',file);\n  const r=await apiForm(\'/api/topups\',fd);\n  if(!r.ok)return toast(r.data.error||\'Could not send request.\');\n  $(\'topupAmount\').value=\'\';$(\'topupReference\').value=\'\';$(\'topupProof\').value=\'\';\n  toast(\'Top-up request sent to admin.\');await refresh(false);\n}\nfunction renderTopups(){\n  if(!S)return;\n  $(\'paymentInstructions\').textContent=(S.settings&&S.settings.paymentInstructions)||\'Admin has not added payment instructions yet.\';\n  const mine=(S.topups||[]).filter(x=>x.user===S.name);\n  $(\'myTopupRows\').innerHTML=mine.length?mine.map(x=>\'<div class="ticket"><b>\'+safe(money(x.amount))+\' · \'+safe(x.method)+\'</b><div class="muted">\'+safe(x.created)+\' · \'+safe(x.status.toUpperCase())+\'</div><div>\'+safe(x.reference||\'\')+\'</div><div class="muted">\'+safe(x.admin_note||\'\')+\'</div></div>\').join(\'\'):\'<div class="empty">No top-up requests yet.</div>\';\n  if(S.role===\'admin\'){\n    const all=S.topups||[];\n    $(\'topupAdminRows\').innerHTML=all.length?all.map(x=>\'<div class="ticket"><b>\'+safe(x.user)+\' · \'+safe(money(x.amount))+\'</b><div class="muted">\'+safe(x.method)+\' · \'+safe(x.created)+\' · \'+safe(x.status.toUpperCase())+\'</div><div>\'+safe(x.reference||\'\')+\'</div><div class="muted">\'+safe(x.admin_note||\'\')+\'</div><div class="mykeys-actions" style="margin-top:8px"><button class="btn" data-proof="\'+safe(x.id)+\'">View proof</button>\'+(x.status===\'pending\'?\'<button class="btn primary" data-approve="\'+safe(x.id)+\'">Approve & add wallet</button><button class="btn danger" data-reject="\'+safe(x.id)+\'">Reject</button>\':\'\')+\'</div></div>\').join(\'\'):\'<div class="empty">No top-up requests.</div>\';\n  }\n}\n$(\'topupAdminRows\').addEventListener(\'click\',async e=>{\n  const id=e.target.dataset.proof;if(id){openTopupProof(id);return}\n  const approve=e.target.dataset.approve;if(approve){if(!confirm(\'Approve this payment and credit the reseller wallet?\'))return;const r=await api(\'/api/admin/topups/\'+encodeURIComponent(approve)+\'/approve\',{});if(!r.ok)return toast(r.data.error||\'Could not approve.\');toast(\'Payment approved and wallet credited.\');await refresh(false);return}\n  const reject=e.target.dataset.reject;if(reject){const note=prompt(\'Reason for rejection (optional):\')||\'\';const r=await api(\'/api/admin/topups/\'+encodeURIComponent(reject)+\'/reject\',{note});if(!r.ok)return toast(r.data.error||\'Could not reject.\');toast(\'Request rejected.\');await refresh(false)}\n});\nasync function openTopupProof(id){\n  let r;try{r=await fetch(\'/api/admin/topups/\'+encodeURIComponent(id)+\'/proof\',{headers:{\'X-Token\':token}})}catch(e){return toast(\'Could not open proof.\')}\n  if(!r.ok)return toast(\'Could not open proof.\');\n  const blob=await r.blob(),url=URL.createObjectURL(blob),w=window.open(\'\',\'_blank\');\n  if(!w){URL.revokeObjectURL(url);return toast(\'Allow pop-ups to view proof.\')}\n  w.document.write(\'<title>Payment proof</title><meta name="viewport" content="width=device-width,initial-scale=1"><body style="margin:0;background:#10091d;display:grid;place-items:center;min-height:100vh"><img style="max-width:96vw;max-height:96vh;object-fit:contain" src="\'+url+\'"></body>\');\n  w.addEventListener(\'beforeunload\',()=>URL.revokeObjectURL(url));\n}\n\n/* admin account and portal settings */\nasync function createAdmin(){\n  const name=$(\'newAdminName\').value.trim(),pass=$(\'newAdminPass\').value;\n  const r=await api(\'/api/admins\',{name,pass});\n  if(!r.ok){$(\'adminCreateMsg\').textContent=r.data.error||\'Could not create admin.\';return}\n  $(\'newAdminName\').value=\'\';$(\'newAdminPass\').value=\'\';$(\'adminCreateMsg\').textContent=\'Admin login created.\';toast(\'Admin login created.\');await refresh(false);\n}\nasync function savePortalSettings(){\n  const r=await api(\'/api/admin/settings\',{paymentInstructions:$(\'adminPaymentInstructions\').value,supportEmail:$(\'adminSupportEmail\').value.trim()});\n  if(!r.ok){$(\'portalSettingsMsg\').textContent=r.data.error||\'Could not save settings.\';return}\n  $(\'portalSettingsMsg\').textContent=\'Saved.\';toast(\'Portal settings saved.\');await refresh(false);\n}\nfunction renderAdminPortal(){\n  if(!S||S.role!==\'admin\')return;\n  $(\'adminPaymentInstructions\').value=(S.settings&&S.settings.paymentInstructions)||\'\';\n  $(\'adminSupportEmail\').value=(S.settings&&S.settings.supportEmail)||\'\';\n  const admins=S.admins||[];\n  $(\'adminUsersRows\').innerHTML=admins.length?admins.map(x=>\'<div class="download-item"><div><b>\'+safe(x.name)+\'</b><div class="muted">Administrator</div></div></div>\').join(\'\'):\'<div class="empty">No admin accounts.</div>\';\n}\n\n/* support tickets */\nasync function createTicket(){\n  const subject=$(\'ticketSubject\').value.trim(),message=$(\'ticketMessage\').value.trim();\n  if(!subject||!message)return toast(\'Enter a subject and message.\');\n  const r=await api(\'/api/support\',{subject,category:$(\'ticketCategory\').value,message});\n  if(!r.ok)return toast(r.data.error||\'Could not send message.\');\n  $(\'ticketSubject\').value=\'\';$(\'ticketMessage\').value=\'\';toast(\'Message sent to admin.\');await refresh(false);\n}\nasync function replyTicket(id){\n  const input=$(\'reply-\'+id),message=input?input.value.trim():\'\';if(!message)return toast(\'Type a reply first.\');\n  const r=await api(\'/api/support/\'+encodeURIComponent(id)+\'/reply\',{message});\n  if(!r.ok)return toast(r.data.error||\'Could not send reply.\');\n  toast(\'Reply sent.\');await refresh(false);\n}\nfunction renderSupport(){\n  if(!S)return;\n  const email=(S.settings&&S.settings.supportEmail)||\'\';\n  $(\'supportContact\').innerHTML=email?\'Support email: <a href="mailto:\'+safe(email)+\'">\'+safe(email)+\'</a>\':\'Use the message form below to contact admin.\';\n  const tickets=S.supportTickets||[];\n  $(\'supportListTitle\').textContent=S.role===\'admin\'?\'Support inbox\':\'My support requests\';\n  $(\'supportTicketRows\').innerHTML=tickets.length?tickets.map(t=>\'<div class="ticket"><div class="mykeys-head"><div><b>\'+safe(t.subject)+\'</b><div class="muted">\'+safe(t.user)+\' · \'+safe(t.category)+\' · \'+safe(t.status.toUpperCase())+\' · \'+safe(t.updated)+\'</div></div></div>\'+(t.messages||[]).map(m=>\'<div class="ticket-message"><small>\'+safe(m.sender)+\' · \'+safe(m.created)+(m.role===\'admin\'?\' · ADMIN\':\'\')+\'</small><div>\'+safe(m.message).replace(/\\n/g,\'<br>\')+\'</div></div>\').join(\'\')+\'<div class="field" style="margin-top:9px"><textarea id="reply-\'+safe(t.id)+\'" rows="2" placeholder="Write a reply"></textarea></div><button class="btn primary" data-ticket-reply="\'+safe(t.id)+\'">Send reply</button></div>\').join(\'\'):\'<div class="empty">No support messages yet.</div>\';\n}\n$(\'supportTicketRows\').addEventListener(\'click\',e=>{const id=e.target.dataset.ticketReply;if(id)replyTicket(id)});\n\n/* downloads */\nasync function addDownload(){\n  const title=$(\'downloadTitle\').value.trim(),url=$(\'downloadUrl\').value.trim(),file=$(\'downloadFile\').files[0];\n  if(!$(\'downloadProduct\').value.trim())return toast(\'Enter the product name.\');\n  if(!title)return toast(\'Enter a download title.\');\n  if(!url&&!file)return toast(\'Add a link or choose a file.\');\n  if(file&&file.size>8*1024*1024)return toast(\'File must be 8 MB or smaller.\');\n  const fd=new FormData();fd.append(\'title\',title);fd.append(\'product\',$(\'downloadProduct\').value.trim());fd.append(\'url\',url);if(file)fd.append(\'file\',file);\n  const r=await apiForm(\'/api/admin/downloads\',fd);\n  if(!r.ok)return toast(r.data.error||\'Could not save download.\');\n  $(\'downloadTitle\').value=\'\';$(\'downloadProduct\').value=\'\';$(\'downloadUrl\').value=\'\';$(\'downloadFile\').value=\'\';toast(\'Download saved.\');await refresh(false);\n}\nfunction renderDownloads(){\n  if(!S)return;const items=S.downloads||[];\n  $(\'downloadRows\').innerHTML=items.length?items.map(x=>\'<div class="download-item"><div><b>\'+safe(x.title)+\'</b><div class="muted">\'+safe(x.product||\'General\')+\' · \'+safe(x.created)+(x.file_name?\' · \'+safe(x.file_name):\'\')+\'</div></div><div class="mykeys-actions">\'+(x.url?\'<a class="btn" href="\'+safe(x.url)+\'" target="_blank" rel="noopener noreferrer">Open link</a>\':\'\')+(x.has_file?\'<button class="btn primary" data-download="\'+safe(x.id)+\'">Download file</button>\':\'\')+(S.role===\'admin\'?\'<button class="btn danger" data-download-delete="\'+safe(x.id)+\'">Delete</button>\':\'\')+\'</div></div>\').join(\'\'):\'<div class="empty">No downloads available.</div>\';\n}\n$(\'downloadRows\').addEventListener(\'click\',async e=>{\n  const id=e.target.dataset.download;if(id){let r;try{r=await fetch(\'/api/downloads/\'+encodeURIComponent(id)+\'/file\',{headers:{\'X-Token\':token}})}catch(err){return toast(\'Download failed.\')};if(!r.ok)return toast(\'Download failed.\');const blob=await r.blob(),url=URL.createObjectURL(blob),a=document.createElement(\'a\');a.href=url;a.download=\'download\';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);return}\n  const del=e.target.dataset.downloadDelete;if(del){if(!confirm(\'Delete this download?\'))return;const r=await api(\'/api/admin/downloads/\'+encodeURIComponent(del),undefined,\'DELETE\');if(!r.ok)return toast(r.data.error||\'Could not delete.\');toast(\'Download deleted.\');await refresh(false)}\n});\n\n/* page-load: restore a session within the last 2 hours */\n(async function start(){\n  const s=loadSession();\n  if(!s){showLogin();return}\n  token=s.token;current={role:s.role,name:s.name};\n  armExpiry(s.expires);\n  if(await refresh(true)){enterApp(false)}else{clearSession();showLogin()}\n})();\n\n/* reseller account: change own password */\nasync function saveMyPassword(){\n  const r=await api(\'/api/password\',{currentPass:$(\'myCurPass\').value,newPass:$(\'myNewPass\').value});\n  if(!r.ok)return $(\'myPassMsg\').textContent=r.data.error||\'Could not change password.\';\n  $(\'myCurPass\').value=\'\';$(\'myNewPass\').value=\'\';$(\'myPassMsg\').textContent=\'Password changed.\';toast(\'Password changed.\');\n}\n\n/* backup + restore (admin) */\nasync function downloadBackup(){\n  const r=await fetch(\'/api/admin/backup\',{headers:{\'X-Token\':token}});\n  if(!r.ok)return toast(\'Could not create backup.\');\n  const blob=await r.blob();\n  const cd=r.headers.get(\'Content-Disposition\')||\'\';\n  const m=cd.match(/filename="([^"]+)"/);\n  const a=document.createElement(\'a\');a.href=URL.createObjectURL(blob);a.download=m?m[1]:\'ShadowX-backup.json\';\n  document.body.appendChild(a);a.click();a.remove();\n  toast(\'Backup downloaded.\');\n}\nasync function restoreBackup(){\n  const f=$(\'restoreFile\').files[0];\n  if(!f)return $(\'restoreMsg\').textContent=\'Choose a backup file first.\';\n  let data;\n  try{data=JSON.parse(await f.text())}catch(e){return $(\'restoreMsg\').textContent=\'This file is not valid.\'}\n  if(!confirm(\'Restore this backup? Accounts, prices, stock and transactions in the file will be added or updated.\'))return;\n  const r=await api(\'/api/admin/restore\',data);\n  if(!r.ok)return $(\'restoreMsg\').textContent=r.data.error||\'Restore failed.\';\n  const c=r.data.counts||{};\n  $(\'restoreMsg\').textContent=\'Restored: \'+Object.keys(c).map(k=>k+\' \'+c[k]).join(\', \')+\'.\';\n  $(\'restoreFile\').value=\'\';toast(\'Backup restored.\');await refresh(false);\n}\n\n</script>\n</body>\n</html>\n'

def tx():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return closing(c)

def money(x):
    return round(float(x or 0), 2)

def init_db():
    with tx() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, pass TEXT, role TEXT, coins REAL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS prices(reseller TEXT, product TEXT, duration TEXT, amount REAL,
            PRIMARY KEY(reseller, product, duration));
        CREATE TABLE IF NOT EXISTS inventory(id TEXT PRIMARY KEY, product TEXT, duration TEXT, key TEXT);
        CREATE TABLE IF NOT EXISTS assigned(id TEXT PRIMARY KEY, product TEXT, duration TEXT, key TEXT,
            owner TEXT, date TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, name TEXT, created INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS products(name TEXT PRIMARY KEY, pos INTEGER);
        CREATE TABLE IF NOT EXISTS durations(label TEXT PRIMARY KEY, amount INTEGER, unit TEXT,
            price REAL, pos INTEGER);
        CREATE TABLE IF NOT EXISTS product_prices(product TEXT, duration TEXT, price REAL,
            PRIMARY KEY(product, duration));
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS transactions(id TEXT PRIMARY KEY, time TEXT, user TEXT, kind TEXT,
            amount REAL, product TEXT, duration TEXT, qty INTEGER, by TEXT, keys TEXT, balance REAL, note TEXT);
        CREATE TABLE IF NOT EXISTS topup_requests(id TEXT PRIMARY KEY, user TEXT, amount REAL, method TEXT,
            reference TEXT, status TEXT DEFAULT 'pending', created TEXT, screenshot BLOB,
            screenshot_name TEXT, screenshot_type TEXT, reviewed_by TEXT, reviewed_at TEXT, admin_note TEXT);
        CREATE TABLE IF NOT EXISTS support_tickets(id TEXT PRIMARY KEY, user TEXT, subject TEXT, category TEXT,
            status TEXT DEFAULT 'open', created TEXT, updated TEXT);
        CREATE TABLE IF NOT EXISTS support_messages(id TEXT PRIMARY KEY, ticket_id TEXT, sender TEXT,
            role TEXT, message TEXT, created TEXT);
        CREATE TABLE IF NOT EXISTS downloads(id TEXT PRIMARY KEY, title TEXT, product TEXT, url TEXT,
            file_data BLOB, file_name TEXT, file_type TEXT, created TEXT);
        """)
        try:
            c.execute('ALTER TABLE sessions ADD COLUMN created INTEGER DEFAULT 0')
        except sqlite3.OperationalError:
            pass
        try:
            c.execute('ALTER TABLE users ADD COLUMN plain TEXT DEFAULT ""')
        except sqlite3.OperationalError:
            pass
        if not c.execute("SELECT 1 FROM users WHERE role = 'admin'").fetchone():
            admin_user = os.environ.get('ADMIN_USER', '').strip() or DEFAULT_ADMIN_USER
            env_pass = os.environ.get('ADMIN_PASS', '')
            admin_hash = generate_password_hash(env_pass) if env_pass else DEFAULT_ADMIN_PASS_HASH
            c.execute('INSERT INTO users(name, pass, role, coins) VALUES(?,?,?,?)', (admin_user, admin_hash, 'admin', 0))
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('payment_instructions','')")
        c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('support_email','')")
        c.commit()

init_db()

def body():
    return request.get_json(silent=True) or {}

def current_user():
    t = request.headers.get('X-Token', '')
    if not t:
        return None
    with tx() as c:
        r = c.execute('SELECT s.token, s.created, u.name, u.role FROM sessions s '
                      'JOIN users u ON u.name = s.name WHERE s.token = ?', (t,)).fetchone()
        if not r:
            return None
        if int(time.time()) - int(r['created'] or 0) > SESSION_SECONDS:
            c.execute('DELETE FROM sessions WHERE token = ?', (t,))
            c.commit()
            return None
        return r

def need(role=None):
    u = current_user()
    if not u:
        return None, (jsonify({'error': 'Please sign in again.'}), 401)
    if role and u['role'] != role:
        return None, (jsonify({'error': 'Not allowed.'}), 403)
    return u, None

def price_for(c, reseller, product, duration):
    r = c.execute('SELECT amount FROM prices WHERE reseller=? AND product=? AND duration=?',
                  (reseller, product, duration)).fetchone()
    if r:
        return money(r['amount'])
    p = c.execute('SELECT price FROM product_prices WHERE product=? AND duration=?',
                  (product, duration)).fetchone()
    return money(p['price']) if p else None

def price_map(c, reseller):
    return {f"{p['product']}|{p['duration']}": money(p['amount']) for p in
            c.execute('SELECT product, duration, amount FROM prices WHERE reseller=?', (reseller,))}

def catalog(c):
    products = [r['name'] for r in c.execute('SELECT name FROM products ORDER BY pos, name')]
    details = [dict(r) for r in c.execute('SELECT label, amount, unit, price FROM durations ORDER BY pos, rowid')]
    details.sort(key=lambda d: (UNITS.index(d['unit']) if d['unit'] in UNITS else 99, d['amount'] or 0))
    return products, details

def valid_pair(c, product, duration):
    return (c.execute('SELECT 1 FROM products WHERE name = ?', (product,)).fetchone() is not None
            and c.execute('SELECT 1 FROM durations WHERE label = ?', (duration,)).fetchone() is not None)

def build_label(amount, unit):
    if unit not in UNITS:
        raise ValueError('bad unit')
    if unit == 'Lifetime':
        return 'Lifetime', 0
    n = int(amount)
    if n < 1 or n > 9999:
        raise ValueError('bad amount')
    return f"{n} {unit}" + ('' if n == 1 else 's'), n

def record_tx(c, user, kind, amount, by, product='', duration='', qty=0, keys='', note=''):
    bal = c.execute('SELECT coins FROM users WHERE name = ?', (user,)).fetchone()['coins']
    c.execute('INSERT INTO transactions VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
              (uuid.uuid4().hex, datetime.now().strftime('%Y-%m-%d %H:%M'), user, kind, money(amount),
               product, duration, qty, by, keys, money(bal), note))

def is_maintenance(c):
    r = c.execute("SELECT value FROM settings WHERE key='maintenance'").fetchone()
    return bool(r and r['value'] == '1')

@app.route('/api/status')
def status():
    with tx() as c:
        return jsonify({'maintenance': is_maintenance(c)})

@app.route('/api/maintenance', methods=['POST'])
def set_maintenance():
    u, err = need('admin')
    if err:
        return err
    on = bool(body().get('on'))
    with tx() as c:
        c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)', ('maintenance', '1' if on else '0'))
        c.commit()
    return jsonify({'ok': True, 'maintenance': on})

@app.route('/')
def index():
    html = INDEX_HTML
    if html is None:
        with open(os.path.join(BASE, 'index.html'), encoding='utf-8') as f:
            html = f.read()
    return Response(html, mimetype='text/html')

@app.route('/api/login', methods=['POST'])
def login():
    d = body()
    name = (d.get('name') or '').strip()
    pw = d.get('pass') or ''
    with tx() as c:
        u = c.execute('SELECT * FROM users WHERE lower(name) = lower(?)', (name,)).fetchone()
        if not u or not check_password_hash(u['pass'], pw):
            return jsonify({'error': 'Incorrect username or password.'}), 401
        token = secrets.token_urlsafe(24)
        c.execute('INSERT INTO sessions VALUES(?,?,?)', (token, u['name'], int(time.time())))
        c.commit()
    return jsonify({'token': token, 'name': u['name'], 'role': u['role'], 'expiresIn': SESSION_SECONDS})

@app.route('/api/logout', methods=['POST'])
def logout():
    with tx() as c:
        c.execute('DELETE FROM sessions WHERE token = ?', (request.headers.get('X-Token', ''),))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/state')
def state():
    u, err = need()
    if err:
        return err
    with tx() as c:
        me = c.execute('SELECT * FROM users WHERE name = ?', (u['name'],)).fetchone()
        products, details = catalog(c)
        out = {'name': me['name'], 'role': me['role'], 'balance': money(me['coins']),
               'productPrices': [dict(r) for r in c.execute('SELECT product, duration, price FROM product_prices')],
               'products': products,
               'durations': [d['label'] for d in details], 'durationDetails': details, 'units': UNITS,
               'prices': price_map(c, me['name']),
               'myKeys': [dict(r) for r in c.execute(
                   'SELECT product, duration, key, owner, date FROM assigned WHERE owner = ? ORDER BY rowid DESC',
                   (me['name'],))],
               'myTransactions': [dict(r) for r in c.execute(
                   'SELECT * FROM transactions WHERE user = ? ORDER BY rowid DESC LIMIT 200', (me['name'],))]}
        subs = {}
        for r in c.execute('SELECT product, duration FROM product_prices'):
            subs.setdefault(r['product'], []).append(r['duration'])
        out['productSubs'] = subs
        out['maintenance'] = is_maintenance(c)
        cfg = {r['key']: r['value'] for r in c.execute("SELECT key,value FROM settings WHERE key IN ('payment_instructions','support_email')")}
        out['settings'] = {'paymentInstructions': cfg.get('payment_instructions',''), 'supportEmail': cfg.get('support_email','')}
        out['topups'] = [dict(r) for r in c.execute(
            'SELECT id,user,amount,method,reference,status,created,reviewed_by,reviewed_at,admin_note FROM topup_requests ' +
            ('' if me['role'] == 'admin' else 'WHERE user = ? ') + 'ORDER BY rowid DESC LIMIT 100',
            (() if me['role'] == 'admin' else (me['name'],)))]
        out['downloads'] = [dict(r) for r in c.execute(
            'SELECT id,title,product,url,file_name,created,CASE WHEN file_data IS NULL THEN 0 ELSE 1 END AS has_file FROM downloads ORDER BY rowid DESC')]
        tickets = c.execute('SELECT * FROM support_tickets ' + ('' if me['role'] == 'admin' else 'WHERE user = ? ') + 'ORDER BY updated DESC LIMIT 100',
                            (() if me['role'] == 'admin' else (me['name'],))).fetchall()
        out['supportTickets'] = []
        for ticket in tickets:
            item = dict(ticket)
            item['messages'] = [dict(m) for m in c.execute('SELECT sender,role,message,created FROM support_messages WHERE ticket_id=? ORDER BY rowid', (ticket['id'],))]
            out['supportTickets'].append(item)
        if me['role'] == 'admin':
            out['admins'] = [{'name': r['name']} for r in c.execute("SELECT name FROM users WHERE role='admin' ORDER BY rowid")]
            out['allKeys'] = [dict(r) for r in c.execute(
                'SELECT product, duration, key, owner, date FROM assigned ORDER BY rowid DESC')]
            out['transactions'] = [dict(r) for r in c.execute(
                'SELECT * FROM transactions ORDER BY rowid DESC LIMIT 1000')]
            out['inventory'] = [dict(r) for r in c.execute(
                'SELECT product, duration, COUNT(*) AS count FROM inventory GROUP BY product, duration')]
            out['inventoryTotal'] = c.execute('SELECT COUNT(*) n FROM inventory').fetchone()['n']
            out['assignedTotal'] = c.execute('SELECT COUNT(*) n FROM assigned').fetchone()['n']
            out['resellers'] = [{'name': r['name'], 'balance': money(r['coins']), 'password': r['plain'] or '',
                                 'prices': price_map(c, r['name'])}
                                for r in c.execute("SELECT name, coins, plain FROM users WHERE role='reseller' ORDER BY rowid")]
    return jsonify(out)

@app.route('/api/stock', methods=['POST'])
def add_stock():
    u, err = need('admin')
    if err:
        return err
    d = body()
    lines = [k.strip() for k in (d.get('keys') or []) if k and str(k).strip()]
    if not lines:
        return jsonify({'error': 'Paste at least one existing key.'}), 400
    added = 0
    with tx() as c:
        if not valid_pair(c, d.get('product'), d.get('duration')):
            return jsonify({'error': 'Choose a valid product and duration.'}), 400
        seen = {r['key'].lower() for r in c.execute('SELECT key FROM inventory')}
        seen |= {r['key'].lower() for r in c.execute('SELECT key FROM assigned')}
        for key in lines:
            if key.lower() in seen:
                continue
            seen.add(key.lower())
            c.execute('INSERT INTO inventory VALUES(?,?,?,?)', (uuid.uuid4().hex, d['product'], d['duration'], key))
            added += 1
        c.commit()
    return jsonify({'added': added})

@app.route('/api/assign', methods=['POST'])
def assign():
    u, err = need()
    if err:
        return err
    d = body()
    product, duration = d.get('product'), d.get('duration')
    try:
        qty = max(1, min(20, int(d.get('qty') or 1)))
    except (TypeError, ValueError):
        qty = 1
    with tx() as c:
        if u['role'] != 'admin' and is_maintenance(c):
            return jsonify({'error': 'The site is under maintenance. Please try again later.', 'maintenance': True}), 503
        if not valid_pair(c, product, duration):
            return jsonify({'error': 'Choose a valid product and duration.'}), 400
        me = c.execute('SELECT * FROM users WHERE name = ?', (u['name'],)).fetchone()
        price = price_for(c, me['name'], product, duration)
        if price is None:
            return jsonify({'error': 'No price is set for this product and subscription yet.'}), 400
        avail = c.execute('SELECT * FROM inventory WHERE product=? AND duration=? ORDER BY rowid',
                          (product, duration)).fetchall()
        if len(avail) < qty:
            return jsonify({'error': f'Not enough keys in stock. Available: {len(avail)}'}), 400
        total = money(price * qty)
        if money(me['coins']) < total:
            return jsonify({'error': f'Insufficient balance. Required: ${total:.2f}'}), 400
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        out = []
        for row in avail[:qty]:
            c.execute('INSERT INTO assigned VALUES(?,?,?,?,?,?)',
                      (uuid.uuid4().hex, row['product'], row['duration'], row['key'], me['name'], now))
            c.execute('DELETE FROM inventory WHERE id = ?', (row['id'],))
            out.append(row['key'])
        c.execute('UPDATE users SET coins = coins - ? WHERE name = ?', (total, me['name']))
        record_tx(c, me['name'], 'purchase', -total, me['name'], product, duration, qty, '\n'.join(out))
        c.commit()
        bal = money(c.execute('SELECT coins FROM users WHERE name = ?', (me['name'],)).fetchone()['coins'])
    return jsonify({'keys': out, 'total': total, 'balance': bal, 'price': price})

@app.route('/api/resellers', methods=['POST'])
def create_reseller():
    u, err = need('admin')
    if err:
        return err
    d = body()
    name = (d.get('name') or '').strip()
    pw = d.get('pass') or ''
    coins = max(0.0, money(d.get('coins') or 0))
    if not name or not pw:
        return jsonify({'error': 'Enter username and password.'}), 400
    with tx() as c:
        if c.execute('SELECT 1 FROM users WHERE lower(name) = lower(?)', (name,)).fetchone():
            return jsonify({'error': 'Username already exists.'}), 400
        c.execute('INSERT INTO users(name, pass, role, coins, plain) VALUES(?,?,?,?,?)',
                  (name, generate_password_hash(pw), 'reseller', coins, pw))
        if coins > 0:
            record_tx(c, name, 'topup', coins, u['name'], note='Starting balance')
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/resellers/<path:name>', methods=['DELETE'])
def delete_reseller(name):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        if not c.execute("SELECT 1 FROM users WHERE name = ? AND role = 'reseller'", (name,)).fetchone():
            return jsonify({'error': 'Reseller not found.'}), 404
        c.execute('DELETE FROM users WHERE name = ?', (name,))
        c.execute('DELETE FROM prices WHERE reseller = ?', (name,))
        c.execute('DELETE FROM assigned WHERE owner = ?', (name,))
        c.execute('DELETE FROM sessions WHERE name = ?', (name,))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/prices', methods=['POST'])
def set_price():
    u, err = need('admin')
    if err:
        return err
    d = body()
    try:
        amount = money(d.get('amount'))
    except (TypeError, ValueError):
        return jsonify({'error': 'Enter a valid price.'}), 400
    if amount < 0:
        return jsonify({'error': 'Enter a valid price.'}), 400
    with tx() as c:
        if not valid_pair(c, d.get('product'), d.get('duration')):
            return jsonify({'error': 'Choose a valid product and duration.'}), 400
        if not c.execute("SELECT 1 FROM users WHERE name = ? AND role = 'reseller'", (d.get('reseller'),)).fetchone():
            return jsonify({'error': 'Select a reseller.'}), 400
        c.execute('INSERT OR REPLACE INTO prices VALUES(?,?,?,?)', (d['reseller'], d['product'], d['duration'], amount))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/coins', methods=['POST'])
def change_coins():
    u, err = need('admin')
    if err:
        return err
    d = body()
    try:
        amount = money(d.get('amount'))
    except (TypeError, ValueError):
        amount = 0.0
    if amount <= 0:
        return jsonify({'error': 'Select an account and enter a valid amount.'}), 400
    mode = d.get('mode')
    note = (d.get('note') or '').strip()[:120]
    with tx() as c:
        r = c.execute('SELECT * FROM users WHERE name = ?', (d.get('reseller'),)).fetchone()
        if not r:
            return jsonify({'error': 'Select an account and enter a valid amount.'}), 400
        if mode == 'remove' and money(r['coins']) < amount:
            return jsonify({'error': 'Insufficient balance.'}), 400
        delta = amount if mode == 'add' else -amount
        c.execute('UPDATE users SET coins = coins + ? WHERE name = ?', (delta, r['name']))
        record_tx(c, r['name'], 'topup' if mode == 'add' else 'deduct', delta, u['name'], note=note)
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/products', methods=['POST'])
def add_product():
    u, err = need('admin')
    if err:
        return err
    name = (body().get('name') or '').strip()[:60]
    if not name:
        return jsonify({'error': 'Type a product name.'}), 400
    with tx() as c:
        if c.execute('SELECT 1 FROM products WHERE lower(name) = lower(?)', (name,)).fetchone():
            return jsonify({'error': 'This product already exists.'}), 400
        pos = c.execute('SELECT COALESCE(MAX(pos), -1) + 1 AS p FROM products').fetchone()['p']
        c.execute('INSERT INTO products VALUES(?,?)', (name, pos))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/products/<path:old>', methods=['PUT', 'DELETE'])
def product_one(old):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        if not c.execute('SELECT 1 FROM products WHERE name = ?', (old,)).fetchone():
            return jsonify({'error': 'Product not found.'}), 404
        if request.method == 'DELETE':
            c.execute('DELETE FROM inventory WHERE product = ?', (old,))
            c.execute('DELETE FROM prices WHERE product = ?', (old,))
            c.execute('DELETE FROM product_prices WHERE product = ?', (old,))
            c.execute('DELETE FROM products WHERE name = ?', (old,))
        else:
            new = (body().get('name') or '').strip()[:60]
            if not new:
                return jsonify({'error': 'Type a product name.'}), 400
            if new != old and c.execute('SELECT 1 FROM products WHERE lower(name) = lower(?)', (new,)).fetchone():
                return jsonify({'error': 'This product already exists.'}), 400
            c.execute('UPDATE products SET name = ? WHERE name = ?', (new, old))
            c.execute('UPDATE inventory SET product = ? WHERE product = ?', (new, old))
            c.execute('UPDATE assigned SET product = ? WHERE product = ?', (new, old))
            c.execute('UPDATE prices SET product = ? WHERE product = ?', (new, old))
            c.execute('UPDATE product_prices SET product = ? WHERE product = ?', (new, old))
            c.execute('UPDATE transactions SET product = ? WHERE product = ?', (new, old))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/durations', methods=['POST'])
def add_duration():
    u, err = need('admin')
    if err:
        return err
    d = body()
    try:
        label, amt = build_label(d.get('amount') or 1, d.get('unit'))
        price = max(0.0, money(d.get('price') or 0))
    except (TypeError, ValueError):
        return jsonify({'error': 'Enter a valid time and price.'}), 400
    with tx() as c:
        if c.execute('SELECT 1 FROM durations WHERE label = ?', (label,)).fetchone():
            return jsonify({'error': 'This duration already exists.'}), 400
        pos = c.execute('SELECT COALESCE(MAX(pos), -1) + 1 AS p FROM durations').fetchone()['p']
        c.execute('INSERT INTO durations VALUES(?,?,?,?,?)', (label, amt, d['unit'], price, pos))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/durations/<path:old>', methods=['PUT', 'DELETE'])
def duration_one(old):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        if not c.execute('SELECT 1 FROM durations WHERE label = ?', (old,)).fetchone():
            return jsonify({'error': 'Duration not found.'}), 404
        if request.method == 'DELETE':
            if c.execute('SELECT 1 FROM inventory WHERE duration = ?', (old,)).fetchone():
                return jsonify({'error': "Remove this duration's keys from stock first."}), 400
            c.execute('DELETE FROM prices WHERE duration = ?', (old,))
            c.execute('DELETE FROM product_prices WHERE duration = ?', (old,))
            c.execute('DELETE FROM durations WHERE label = ?', (old,))
        else:
            d = body()
            try:
                label, amt = build_label(d.get('amount') or 1, d.get('unit'))
                price = max(0.0, money(d.get('price') or 0))
            except (TypeError, ValueError):
                return jsonify({'error': 'Enter a valid time and price.'}), 400
            if label != old and c.execute('SELECT 1 FROM durations WHERE label = ?', (label,)).fetchone():
                return jsonify({'error': 'This duration already exists.'}), 400
            c.execute('UPDATE durations SET label=?, amount=?, unit=?, price=? WHERE label = ?',
                      (label, amt, d['unit'], price, old))
            if label != old:
                c.execute('UPDATE inventory SET duration = ? WHERE duration = ?', (label, old))
                c.execute('UPDATE assigned SET duration = ? WHERE duration = ?', (label, old))
                c.execute('UPDATE prices SET duration = ? WHERE duration = ?', (label, old))
                c.execute('UPDATE product_prices SET duration = ? WHERE duration = ?', (label, old))
                c.execute('UPDATE transactions SET duration = ? WHERE duration = ?', (label, old))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/account', methods=['POST'])
def change_account():
    u, err = need('admin')
    if err:
        return err
    d = body()
    with tx() as c:
        me = c.execute('SELECT * FROM users WHERE name = ?', (u['name'],)).fetchone()
        if not check_password_hash(me['pass'], d.get('currentPass') or ''):
            return jsonify({'error': 'Current password is wrong.'}), 400
        new_name = (d.get('newName') or '').strip() or me['name']
        if len(new_name) > 60:
            return jsonify({'error': 'Username is too long.'}), 400
        if new_name.lower() != me['name'].lower() and \
                c.execute('SELECT 1 FROM users WHERE lower(name) = lower(?)', (new_name,)).fetchone():
            return jsonify({'error': 'That username is taken.'}), 400
        new_pass = d.get('newPass') or ''
        if new_pass and len(new_pass) < 6:
            return jsonify({'error': 'New password must be at least 6 characters.'}), 400
        pw_hash = generate_password_hash(new_pass) if new_pass else me['pass']
        c.execute('UPDATE users SET name = ?, pass = ? WHERE name = ?', (new_name, pw_hash, me['name']))
        c.execute('UPDATE sessions SET name = ? WHERE name = ?', (new_name, me['name']))
        c.commit()
    return jsonify({'ok': True, 'name': new_name})


@app.route('/api/product-subs', methods=['POST'])
def product_sub_add():
    u, err = need('admin')
    if err:
        return err
    d = body()
    if d.get('price') in (None, ''):
        return jsonify({'error': 'Enter a price.'}), 400
    try:
        label, amt = build_label(d.get('amount') or 1, d.get('unit'))
        price = money(d.get('price'))
    except (TypeError, ValueError):
        return jsonify({'error': 'Enter a valid time and price.'}), 400
    if price < 0:
        return jsonify({'error': 'Enter a valid price.'}), 400
    with tx() as c:
        if not c.execute('SELECT 1 FROM products WHERE name = ?', (d.get('product'),)).fetchone():
            return jsonify({'error': 'Choose a product first.'}), 400
        if not c.execute('SELECT 1 FROM durations WHERE label = ?', (label,)).fetchone():
            pos = c.execute('SELECT COALESCE(MAX(pos), -1) + 1 AS p FROM durations').fetchone()['p']
            c.execute('INSERT INTO durations VALUES(?,?,?,?,?)', (label, amt, d['unit'], 0, pos))
        c.execute('INSERT OR REPLACE INTO product_prices VALUES(?,?,?)', (d['product'], label, price))
        c.commit()
    return jsonify({'ok': True, 'label': label})

@app.route('/api/product-prices', methods=['POST', 'DELETE'])
def product_price():
    u, err = need('admin')
    if err:
        return err
    d = body()
    with tx() as c:
        if not valid_pair(c, d.get('product'), d.get('duration')):
            return jsonify({'error': 'Choose a valid product and subscription.'}), 400
        if request.method == 'DELETE':
            if c.execute('SELECT 1 FROM inventory WHERE product=? AND duration=?', (d['product'], d['duration'])).fetchone():
                return jsonify({'error': "Remove this subscription's keys from stock first."}), 400
            c.execute('DELETE FROM product_prices WHERE product=? AND duration=?', (d['product'], d['duration']))
            c.execute('DELETE FROM prices WHERE product=? AND duration=?', (d['product'], d['duration']))
            if not c.execute('SELECT 1 FROM product_prices WHERE duration=?', (d['duration'],)).fetchone() and \
               not c.execute('SELECT 1 FROM inventory WHERE duration=?', (d['duration'],)).fetchone():
                c.execute('DELETE FROM durations WHERE label=?', (d['duration'],))
        else:
            try:
                price = money(d.get('price'))
            except (TypeError, ValueError):
                return jsonify({'error': 'Enter a valid price.'}), 400
            if price < 0 or d.get('price') in (None, ''):
                return jsonify({'error': 'Enter a valid price.'}), 400
            c.execute('INSERT OR REPLACE INTO product_prices VALUES(?,?,?)', (d['product'], d['duration'], price))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/password', methods=['POST'])
def change_password():
    u, err = need()
    if err:
        return err
    d = body()
    new_pass = d.get('newPass') or ''
    if len(new_pass) < 6:
        return jsonify({'error': 'New password must be at least 6 characters.'}), 400
    with tx() as c:
        me = c.execute('SELECT * FROM users WHERE name = ?', (u['name'],)).fetchone()
        if not check_password_hash(me['pass'], d.get('currentPass') or ''):
            return jsonify({'error': 'Current password is wrong.'}), 400
        c.execute('UPDATE users SET pass = ?, plain = ? WHERE name = ?',
                  (generate_password_hash(new_pass), new_pass, me['name']))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/admins', methods=['POST'])
def create_admin_user():
    u, err = need('admin')
    if err:
        return err
    d = body()
    name = (d.get('name') or '').strip()[:60]
    password = d.get('pass') or ''
    if not name or len(password) < 6:
        return jsonify({'error': 'Enter a username and a password of at least 6 characters.'}), 400
    with tx() as c:
        if c.execute('SELECT 1 FROM users WHERE lower(name)=lower(?)', (name,)).fetchone():
            return jsonify({'error': 'That username already exists.'}), 400
        c.execute('INSERT INTO users(name,pass,role,coins,plain) VALUES(?,?,?,?,?)',
                  (name, generate_password_hash(password), 'admin', 0, ''))
        c.commit()
    return jsonify({'ok': True, 'name': name})

@app.route('/api/admin/settings', methods=['POST'])
def save_portal_settings():
    u, err = need('admin')
    if err:
        return err
    d = body()
    instructions = (d.get('paymentInstructions') or '').strip()[:2000]
    email = (d.get('supportEmail') or '').strip()[:254]
    if email and ('@' not in email or ' ' in email):
        return jsonify({'error': 'Enter a valid support email address.'}), 400
    with tx() as c:
        c.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', ('payment_instructions', instructions))
        c.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)', ('support_email', email))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/topups', methods=['POST'])
def submit_topup():
    u, err = need()
    if err:
        return err
    if u['role'] != 'reseller':
        return jsonify({'error': 'Only reseller accounts can request wallet top-ups.'}), 403
    try:
        amount = money(request.form.get('amount'))
    except (TypeError, ValueError):
        amount = 0
    method = (request.form.get('method') or '').strip()[:60]
    reference = (request.form.get('reference') or '').strip()[:120]
    proof = request.files.get('proof')
    if amount <= 0 or not method or not proof:
        return jsonify({'error': 'Enter an amount, payment method and screenshot.'}), 400
    if not proof.mimetype.startswith('image/'):
        return jsonify({'error': 'Payment proof must be an image.'}), 400
    data = proof.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        return jsonify({'error': 'Screenshot must be 5 MB or smaller.'}), 400
    with tx() as c:
        rid = uuid.uuid4().hex
        c.execute('INSERT INTO topup_requests(id,user,amount,method,reference,status,created,screenshot,screenshot_name,screenshot_type) VALUES(?,?,?,?,?,?,?,?,?,?)',
                  (rid, u['name'], amount, method, reference, 'pending', datetime.now().strftime('%Y-%m-%d %H:%M'),
                   sqlite3.Binary(data), os.path.basename(proof.filename or 'proof'), proof.mimetype))
        c.commit()
    return jsonify({'ok': True, 'id': rid})

@app.route('/api/admin/topups/<rid>/proof')
def topup_proof(rid):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        row = c.execute('SELECT screenshot,screenshot_name,screenshot_type FROM topup_requests WHERE id=?', (rid,)).fetchone()
    if not row or not row['screenshot']:
        return jsonify({'error': 'Payment proof not found.'}), 404
    return Response(row['screenshot'], mimetype=row['screenshot_type'] or 'application/octet-stream',
                    headers={'Content-Disposition': 'inline; filename="' + (row['screenshot_name'] or 'proof').replace('"','') + '"', 'X-Content-Type-Options': 'nosniff'})

@app.route('/api/admin/topups/<rid>/approve', methods=['POST'])
def approve_topup(rid):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        row = c.execute('SELECT * FROM topup_requests WHERE id=?', (rid,)).fetchone()
        if not row:
            return jsonify({'error': 'Request not found.'}), 404
        if row['status'] != 'pending':
            return jsonify({'error': 'This request has already been reviewed.'}), 409
        user = c.execute('SELECT name FROM users WHERE name=? AND role=\'reseller\'', (row['user'],)).fetchone()
        if not user:
            return jsonify({'error': 'Reseller account no longer exists.'}), 404
        c.execute('UPDATE users SET coins=coins+? WHERE name=?', (row['amount'], row['user']))
        c.execute("UPDATE topup_requests SET status='approved',reviewed_by=?,reviewed_at=?,admin_note='Wallet credited' WHERE id=?",
                  (u['name'], datetime.now().strftime('%Y-%m-%d %H:%M'), rid))
        record_tx(c, row['user'], 'topup', row['amount'], u['name'], note='Approved wallet top-up · ' + row['method'])
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/admin/topups/<rid>/reject', methods=['POST'])
def reject_topup(rid):
    u, err = need('admin')
    if err:
        return err
    note = (body().get('note') or 'Payment could not be verified.').strip()[:300]
    with tx() as c:
        row = c.execute('SELECT status FROM topup_requests WHERE id=?', (rid,)).fetchone()
        if not row:
            return jsonify({'error': 'Request not found.'}), 404
        if row['status'] != 'pending':
            return jsonify({'error': 'This request has already been reviewed.'}), 409
        c.execute("UPDATE topup_requests SET status='rejected',reviewed_by=?,reviewed_at=?,admin_note=? WHERE id=?",
                  (u['name'], datetime.now().strftime('%Y-%m-%d %H:%M'), note, rid))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/support', methods=['POST'])
def create_support_ticket():
    u, err = need()
    if err:
        return err
    if u['role'] != 'reseller':
        return jsonify({'error': 'Only reseller accounts can open support tickets.'}), 403
    d = body()
    subject = (d.get('subject') or '').strip()[:100]
    message = (d.get('message') or '').strip()[:3000]
    category = (d.get('category') or 'Other').strip()[:60]
    if not subject or not message:
        return jsonify({'error': 'Enter a subject and message.'}), 400
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    with tx() as c:
        tid = uuid.uuid4().hex
        c.execute('INSERT INTO support_tickets VALUES(?,?,?,?,?,?,?)', (tid, u['name'], subject, category, 'open', now, now))
        c.execute('INSERT INTO support_messages VALUES(?,?,?,?,?,?)', (uuid.uuid4().hex, tid, u['name'], 'reseller', message, now))
        c.commit()
    return jsonify({'ok': True, 'id': tid})

@app.route('/api/support/<tid>/reply', methods=['POST'])
def reply_support_ticket(tid):
    u, err = need()
    if err:
        return err
    message = (body().get('message') or '').strip()[:3000]
    if not message:
        return jsonify({'error': 'Type a message.'}), 400
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    with tx() as c:
        ticket = c.execute('SELECT * FROM support_tickets WHERE id=?', (tid,)).fetchone()
        if not ticket:
            return jsonify({'error': 'Support request not found.'}), 404
        if u['role'] != 'admin' and ticket['user'] != u['name']:
            return jsonify({'error': 'Not allowed.'}), 403
        role = 'admin' if u['role'] == 'admin' else 'reseller'
        status = 'answered' if role == 'admin' else 'open'
        c.execute('INSERT INTO support_messages VALUES(?,?,?,?,?,?)', (uuid.uuid4().hex, tid, u['name'], role, message, now))
        c.execute('UPDATE support_tickets SET status=?,updated=? WHERE id=?', (status, now, tid))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/admin/downloads', methods=['POST'])
def add_download():
    u, err = need('admin')
    if err:
        return err
    title = (request.form.get('title') or '').strip()[:120]
    product = (request.form.get('product') or '').strip()[:80]
    url = (request.form.get('url') or '').strip()[:1000]
    upload = request.files.get('file')
    if not product:
        return jsonify({'error': 'Enter the product name.'}), 400
    if not title:
        return jsonify({'error': 'Enter a download title.'}), 400
    if url and not url.lower().startswith(('https://','http://')):
        return jsonify({'error': 'Download links must start with http:// or https://.'}), 400
    data = None
    filename = None
    mimetype = None
    if upload:
        data = upload.read(8 * 1024 * 1024 + 1)
        if len(data) > 8 * 1024 * 1024:
            return jsonify({'error': 'File must be 8 MB or smaller.'}), 400
        filename = os.path.basename(upload.filename or 'download.bin')[:200]
        mimetype = upload.mimetype or 'application/octet-stream'
    if not url and not data:
        return jsonify({'error': 'Add an external link or upload a file.'}), 400
    with tx() as c:
        c.execute('INSERT INTO downloads VALUES(?,?,?,?,?,?,?,?)',
                  (uuid.uuid4().hex, title, product, url, sqlite3.Binary(data) if data is not None else None,
                   filename, mimetype, datetime.now().strftime('%Y-%m-%d %H:%M')))
        c.commit()
    return jsonify({'ok': True})

@app.route('/api/downloads/<did>/file')
def download_file(did):
    u, err = need()
    if err:
        return err
    with tx() as c:
        row = c.execute('SELECT file_data,file_name,file_type FROM downloads WHERE id=?', (did,)).fetchone()
    if not row or not row['file_data']:
        return jsonify({'error': 'File not found.'}), 404
    filename = (row['file_name'] or 'download').replace('"','')
    return Response(row['file_data'], mimetype=row['file_type'] or 'application/octet-stream',
                    headers={'Content-Disposition': 'attachment; filename="' + filename + '"', 'X-Content-Type-Options': 'nosniff'})

@app.route('/api/admin/downloads/<did>', methods=['DELETE'])
def delete_download(did):
    u, err = need('admin')
    if err:
        return err
    with tx() as c:
        c.execute('DELETE FROM downloads WHERE id=?', (did,))
        c.commit()
    return jsonify({'ok': True})

BACKUP_TABLES = ['users', 'products', 'durations', 'product_prices', 'prices', 'inventory', 'assigned', 'transactions', 'settings', 'topup_requests', 'support_tickets', 'support_messages', 'downloads']

@app.route('/api/admin/backup')
def make_backup():
    u, err = need('admin')
    if err:
        return err
    data = {'app': 'ShadowXcheatZz dashboard', 'version': 2, 'created': datetime.now().isoformat(timespec='seconds')}
    with tx() as c:
        for t in BACKUP_TABLES:
            rows = []
            for row in c.execute(f'SELECT * FROM {t}'):
                item = dict(row)
                for field in ('screenshot', 'file_data'):
                    if isinstance(item.get(field), (bytes, bytearray)):
                        item[field] = base64.b64encode(item[field]).decode('ascii')
                        item[field + '_base64'] = True
                rows.append(item)
            data[t] = rows
    fname = 'ShadowX-backup-' + datetime.now().strftime('%Y%m%d-%H%M') + '.json'
    return Response(json.dumps(data, indent=1), mimetype='application/json',
                    headers={'Content-Disposition': f'attachment; filename="{fname}"'})

@app.route('/api/admin/restore', methods=['POST'])
def restore_backup():
    u, err = need('admin')
    if err:
        return err
    data = body()
    if data.get('app') != 'ShadowXcheatZz dashboard':
        return jsonify({'error': 'This file is not a dashboard backup.'}), 400
    counts = {}
    with tx() as c:
        n = 0
        for r in data.get('users', []):
            if r.get('role') not in ('admin', 'reseller') or not r.get('name') or not r.get('pass'):
                continue
            if r.get('role') == 'admin' and r.get('name') == u['name']:
                c.execute('UPDATE users SET coins = ? WHERE name = ?', (money(r.get('coins')), u['name']))
                counts['admin wallet'] = 1
                continue
            c.execute('INSERT OR REPLACE INTO users(name, pass, role, coins, plain) VALUES(?,?,?,?,?)',
                      (r['name'], r['pass'], r['role'], money(r.get('coins')), r.get('plain') or ''))
            n += 1
        counts['accounts'] = n
        restore_columns = {
            'products': ['name','pos'], 'durations': ['label','amount','unit','price','pos'],
            'product_prices': ['product','duration','price'], 'prices': ['reseller','product','duration','amount'],
            'inventory': ['id','product','duration','key'], 'assigned': ['id','product','duration','key','owner','date'],
            'transactions': ['id','time','user','kind','amount','product','duration','qty','by','keys','balance','note'],
            'settings': ['key','value'],
            'topup_requests': ['id','user','amount','method','reference','status','created','screenshot','screenshot_name','screenshot_type','reviewed_by','reviewed_at','admin_note'],
            'support_tickets': ['id','user','subject','category','status','created','updated'],
            'support_messages': ['id','ticket_id','sender','role','message','created'],
            'downloads': ['id','title','product','url','file_data','file_name','file_type','created']
        }
        for t in ['products', 'durations', 'product_prices', 'prices']:
            rows = data.get(t, [])
            for item in rows:
                cols = [k for k in restore_columns[t] if k in item]
                if not cols: continue
                c.execute(f"INSERT OR REPLACE INTO {t}({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})",
                          tuple(item.get(k) for k in cols))
            counts[t] = len(rows)
        for t in ['inventory', 'assigned', 'transactions']:
            rows = data.get(t, [])
            for item in rows:
                cols = [k for k in restore_columns[t] if k in item]
                if not cols: continue
                c.execute(f"INSERT OR IGNORE INTO {t}({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})",
                          tuple(item.get(k) for k in cols))
            counts[t] = len(rows)
        for t in ['settings', 'topup_requests', 'support_tickets', 'support_messages', 'downloads']:
            rows = data.get(t, [])
            for raw in rows:
                item = dict(raw)
                for field in ('screenshot', 'file_data'):
                    if item.pop(field + '_base64', False) and item.get(field):
                        try: item[field] = sqlite3.Binary(base64.b64decode(item[field], validate=True))
                        except Exception: item[field] = None
                cols = [k for k in restore_columns[t] if k in item]
                if not cols: continue
                c.execute(f"INSERT OR REPLACE INTO {t}({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})",
                          tuple(item.get(k) for k in cols))
            counts[t] = len(rows)
        c.commit()
    return jsonify({'ok': True, 'counts': counts})

if __name__ == '__main__':
    app.run(debug=True, port=5000)

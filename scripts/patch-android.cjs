// 在 cap add android 之后运行：补上精确闹钟权限、通知小图标、固定签名和版本号
const fs = require('fs'), path = require('path');
const A = path.join(__dirname, '..', 'android', 'app');
const must = (ok, what) => { if (!ok) { console.error('patch-android: 没找到 ' + what); process.exit(1); } };

// 1. 休息结束提醒要准时：USE_EXACT_ALARM 安装即授予，不用让用户去设置里开
const mf = path.join(A, 'src/main/AndroidManifest.xml');
let m = fs.readFileSync(mf, 'utf8');
if (!m.includes('USE_EXACT_ALARM')) {
  must(m.includes('</manifest>'), 'AndroidManifest');
  m = m.replace('</manifest>', '    <uses-permission android:name="android.permission.USE_EXACT_ALARM" />\n</manifest>');
  fs.writeFileSync(mf, m);
}

// 2. 通知栏小图标（白色剪影）
const dr = path.join(A, 'src/main/res/drawable-xxxhdpi');
fs.mkdirSync(dr, { recursive: true });
fs.copyFileSync(path.join(__dirname, '..', 'assets', 'ic_stat_dragonbro.png'), path.join(dr, 'ic_stat_dragonbro.png'));

// 3. 固定签名 + 递增版本号：以后的新版本能直接覆盖安装，记录不会丢
const gf = path.join(A, 'build.gradle');
let g = fs.readFileSync(gf, 'utf8');
const n = parseInt(process.env.GITHUB_RUN_NUMBER || '1', 10);
must(/versionCode \d+/.test(g) && /versionName "[^"]*"/.test(g), 'versionCode/versionName');
g = g.replace(/versionCode \d+/, 'versionCode ' + n).replace(/versionName "[^"]*"/, 'versionName "1.1.' + n + '"');
if (!g.includes('dragonbro-debug.keystore')) {
  must(/\nandroid \{\n/.test(g), 'android { 块');
  g = g.replace(/\nandroid \{\n/, `\nandroid {\n    signingConfigs {\n        debug {\n            storeFile rootProject.file('../signing/dragonbro-debug.keystore')\n            storePassword 'android'\n            keyAlias 'androiddebugkey'\n            keyPassword 'android'\n        }\n    }\n`);
}
fs.writeFileSync(gf, g);
console.log('patch-android: 完成，版本 1.1.' + n);

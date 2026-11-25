# ZFAN Paper B2B Website

卓梵纸品海外独立站源码仓库。  
Live site: **https://zfanpaper.com**

## 网站用途 / Purpose

面向海外进口商、经销商、印刷厂和商超供应商的 B2B 询盘网站。网站把产品规格、MOQ、打样与交期、付款和贸易条款直接展示给买家，并通过询盘表单收集精准询盘，转发到 `lynn.lee@zfanpaper.com`。

主营：热敏纸、无芯卷/大卷、热敏标签、无碳纸、蜡基/混合基碳带。仅做 B2B 批发，不接受零售订单；试单数量可个案讨论。

## 技术栈 / Tech Stack

- 静态站：HTML5 + CSS3 + 原生 JavaScript，无前端框架、无后端、无数据库
- 托管：GitHub Pages，公开仓库 `Lynn1273446809.github.io`
- 域名：`zfanpaper.com` / `www.zfanpaper.com`，通过仓库根目录 `CNAME` 绑定
- 表单：`FormSubmit.co` AJAX 提交到企业邮箱，失败时自动 `mailto` 兜底
- 图片：产品与工厂图压缩为 WebP 后以内嵌形式封装为 SVG，便于纯文本仓库托管
- SEO：`sitemap.xml`、`robots.txt`、页面 canonical 链接、结构化组织信息
- 响应式：桌面、平板、手机自适应

## 目录结构 / Structure

```text
.
├── index.html          首页：产品概览 / 规格 / 供应链 / FAQ / 询盘
├── products.html       产品页：12 张产品卡、品类筛选、规格与 MOQ
├── about.html          供应链与品控，标注合作工厂场景
├── faq.html            17 个高频买家问题
├── contact.html        主询盘表单与直连方式
├── privacy.html        隐私政策与 FormSubmit.co 数据处理说明
├── thanks.html         表单提交成功页
├── sitemap.xml         搜索引擎站点地图
├── robots.txt          抓取规则与 sitemap 声明
├── CNAME               自定义域名 zfanpaper.com
├── logo-mark.svg       ZF 品牌站标
└── assets/
    ├── site.css        全站共享样式
    ├── site.js         表单提交、筛选、导航、规格 Tab、URL 预填
    └── web/            产品与生产图片（SVG 封装 WebP）
```

## 如何更新 / How to Update

**网页直接改：** 在 GitHub 仓库中打开对应文件 → 点击铅笔图标 → 修改 → `Commit changes`。GitHub Pages 通常 1–2 分钟内自动更新。

**本地批量改：** 修改工作区 `site/` 目录中的文件后，运行部署脚本推送到 `main`。脚本可带提交说明，例如：

```powershell
powershell -ExecutionPolicy Bypass -File "deploy-to-github.ps1" -CommitMessage "Update product specs"
```

**改询盘接收邮箱：** 编辑 `assets/site.js` 中的 FormSubmit.co 地址与 `mailto` 兜底地址。首次使用 FormSubmit.co 时，需到 `lynn.lee@zfanpaper.com` 点击激活确认邮件。

**改域名：** 修改根目录 `CNAME`，同时在域名注册商处保持 4 条 A 记录指向 GitHub Pages IP，`www` 用 CNAME 指向 `lynn1273446809.github.io`。

**提交给 Google：** Search Console 验证域名所有权后，提交 `https://zfanpaper.com/sitemap.xml`。

## 联系方式 / Contact

**Lynn Lee**  
ANJI ZHUOFAN TRADING CO., LTD.  
Email: lynn.lee@zfanpaper.com  
WhatsApp / WeChat: +86 157 0572 2931  
Anji, Zhejiang, China

## 合规说明 / Notes

- 工厂照片为长期合作工厂场景，不是 ANJI ZHUOFAN 自有工厂。
- FSC 文件与 SGS 报告由合作工厂按订单型号提供。
- 本仓库为公开仓库，禁止提交客户名单、询盘数据、合同、报价、账号密码或任何凭证。潜在客户资料请留在本地客户档案或私有空间。

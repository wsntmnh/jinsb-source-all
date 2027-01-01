# jinsb插件源大全

汇总26个源去重509个插件。jinsb添加源网址：

https://raw.githubusercontent.com/wsntmnh/jinsb-source-all/main/repo.json

插件文件从原源下载，保留原作者署名。

## 自动更新

GitHub Actions 每小时自动重新抓取全部上游源并合并（`.github/workflows/update.yml`），有变化才提交更新 repo.json，无变化不提交。上面源更新后，最多等1小时这里自动同步；jinsb 里刷新源即可看到新插件，不用重新添加网址。也可以在仓库 Actions 页手动点 Run workflow 立即更新。抓取成功的源少于20个或插件少于300个时中止、不覆盖旧 repo.json。

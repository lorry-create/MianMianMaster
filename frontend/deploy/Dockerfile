# 面面俱到 - 静态站点部署
# 构建方式：在项目根目录 npm run build 后，把 dist 目录放到本 Dockerfile 同级
FROM nginx:1.27-alpine

# 自定义 nginx 配置：支持 history 路由回退、静态资源缓存、gzip
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 复制构建产物
COPY dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1

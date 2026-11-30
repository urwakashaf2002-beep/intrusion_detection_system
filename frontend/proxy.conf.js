// Angular dev-server proxy: the browser calls /api/* on port 4200 and the
// dev server forwards it to Flask, so no cross-origin request is needed.
//   Local run (ng serve on this PC): Flask is at http://127.0.0.1:5000
//   Docker Compose: API_TARGET=http://backend:5000 (the Compose service name).
//   The proxy runs inside the frontend container, so it can resolve "backend";
//   the browser itself never has to.
module.exports = {
  '/api': {
    target: process.env.API_TARGET || 'http://127.0.0.1:5000',
    secure: false,
    changeOrigin: true,
    pathRewrite: { '^/api': '' },
  },
};

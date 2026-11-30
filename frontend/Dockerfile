# ---- SENTINEL-LSNM frontend: Angular development server ----
# Same Node.js major version used on the laptop and in CI
FROM node:24-alpine

WORKDIR /app

# Install packages first (cached layer); npm ci installs the exact locked versions
COPY package*.json ./
RUN npm ci

COPY . .

# Do not ask the Angular analytics question inside the container
ENV NG_CLI_ANALYTICS=false

EXPOSE 4200
# 0.0.0.0 makes the dev server reachable from outside the container
CMD ["npm", "start", "--", "--host", "0.0.0.0", "--port", "4200"]

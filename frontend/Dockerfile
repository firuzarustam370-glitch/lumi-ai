FROM node:22-bookworm-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm install
COPY . .
ARG VITE_API_URL
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build
ENV NODE_ENV=production
CMD ["sh", "-c", "npx serve -s dist -l tcp://0.0.0.0:${PORT:-4173}"]

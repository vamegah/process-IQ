# Frontend image for local development.
# Requires frontend/package.json and package-lock.json, created in task 15.
FROM node:24.23.0-alpine3.25

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

USER node

EXPOSE 3000
CMD ["npm", "run", "dev", "--", "--hostname", "0.0.0.0"]

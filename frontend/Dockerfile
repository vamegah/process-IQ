# Frontend image for local development.
# Requires frontend/package.json and package-lock.json, created in task 15.
FROM node:24.23.0-alpine3.25

WORKDIR /app

# Own /app as node so npm ci, node_modules and `next dev` (.next) can write.
RUN chown node:node /app

USER node

COPY --chown=node:node package.json package-lock.json ./
RUN npm ci

COPY --chown=node:node . .

EXPOSE 3000
CMD ["npm", "run", "dev", "--", "--hostname", "0.0.0.0"]

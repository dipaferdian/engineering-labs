FROM node:24-slim

WORKDIR /app

COPY server.js ./

ENV NODE_ENV=production

USER node

EXPOSE 3000

CMD ["node", "server.js"]
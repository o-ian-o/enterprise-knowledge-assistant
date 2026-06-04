FROM node:20-alpine

WORKDIR /app

# Install dependencies first (better Docker layer caching)
COPY package.json package-lock.json* ./
RUN npm install

# Copy the rest of the application code
COPY . .

EXPOSE 5173

# Start the Vite dev server, bound to all interfaces for Docker
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

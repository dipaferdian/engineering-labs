  # curl header only response
  curl -I -X <http method> <url>

  # curl body and header response
  curl -i -X  <http method> <url>

  # curl with body json request
  curl -X <http method> <url> \
    -H "Content-Type: application/json" \
    -H "Authorization: "
    -d '{}'

  # proxy listener
  curl -v --proxy http://127.0.0.1:8081 \
      http://localhost:3000/

# with specific ip target
curl -v \
  --resolve shop.lab.test:8080:127.0.0.1 \
  http://shop.lab.test:8080/
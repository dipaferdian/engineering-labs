
# log access log in real time show only new lines
sudo tail -n 0 -f /var/log/nginx/access.log

# log access log in real time
sudo tail -f /var/log/nginx/access.log

# test nginx configuration and reload nginx
sudo nginx -t && sudo systemctl reload nginx

# count distribution
seq 1 30 | xargs -P 6 -I '{}' \
  sh -c 'curl -s http://lb.lab.test:8082/products |
  jq -r ".instance"' | sort | uniq -c
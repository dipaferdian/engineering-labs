
# log access log in real time show only new lines
sudo tail -n 0 -f /var/log/nginx/access.log

# log access log in real time
sudo tail -f /var/log/nginx/access.log

# test nginx configuration and reload nginx
sudo nginx -t && sudo systemctl reload nginx
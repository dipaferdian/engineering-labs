  openssl x509 \
  -inform DER \
  -in ~/Downloads/cacert.der \
  -out ~/Downloads/burp-ca.crt

    # full certificate information
  openssl s_client -connect hackycorp.com:443 -servername hackycorp.com </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates

  # only show certificate information
  openssl s_client -connect hackycorp.com:443 -servername hackycorp.com

  # take a look san for more details
  echo | openssl s_client -connect hackycorp.com:443 -servername hackycorp.com 2>/dev/null | openssl x509 -noout -text

# check symbolic link
ls -l /etc/nginx/sites-enabled/
sudo ss -ltnp | grep nginx

# unlink 
sudo unlink /etc/nginx/sites-enabled/web-server-lab

# activate symbolic link
sudo ln -s \
  /etc/nginx/sites-available/virtual-host-lab \
  /etc/nginx/sites-enabled/virtual-host-lab

# check config
sudo nginx -t

# start
sudo systemctl start nginx

# reload
sudo systemctl reload nginx
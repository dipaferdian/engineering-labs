# remove cache service worker
rm -rf ~/.config/Code/Service\ Worker
rm -rf ~/.config/Code/Cache
rm -rf ~/.config/Code/CachedData
rm -rf ~/.config/Code/GPUCache
rm -rf ~/.config/Code/Code\ Cache

# use proxy
google-chrome \
  --user-data-dir=/tmp/chrome-burp \
  --proxy-server="127.0.0.1:8080" \
  --proxy-bypass-list="<-loopback>"


# show ports
sudo ss -tulnp
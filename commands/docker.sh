  # view log
  docker logs -f dns-axfr-lab

  # view one shoot
  docker logs -f dns-axfr-lab

  # restart service after change configuration
  docker compose -f systems-infrastructure/networking/dns/axfr/compose.yml restart dns
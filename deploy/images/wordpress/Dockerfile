# SIC golden image: the official WordPress (Apache) image listening on 8080.
#
# The official image binds port 80, which needs root. The SIC policy rejects
# ports below 1024 (SecurityContextValidator, rule 1), so the institution
# publishes this variant in its own registry and the MCP tool requests it:
#
#   docker build -t harbor.universidad.edu/sic/wordpress:6.8.3-apache-8080 deploy/images/wordpress
#   docker push   harbor.universidad.edu/sic/wordpress:6.8.3-apache-8080
#
# It runs as www-data, or as an arbitrary UID in group 0 (OpenShift restricted SCC):
# the WordPress files are copied at build time, so the entrypoint does not need to
# change their permissions when the container starts.
FROM docker.io/library/wordpress:6.8.3-php8.3-apache

RUN sed -ri 's/^Listen 80$/Listen 8080/' /etc/apache2/ports.conf \
 && sed -ri 's/<VirtualHost \*:80>/<VirtualHost *:8080>/' /etc/apache2/sites-available/000-default.conf \
 && cp -a /usr/src/wordpress/. /var/www/html/ \
 && chgrp -R 0 /var/www/html \
 && chmod -R g=u /var/www/html

USER www-data
EXPOSE 8080

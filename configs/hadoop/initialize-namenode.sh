#!/bin/sh
set -eu
test -z "$(ls -A /var/lib/hdfs)" || {
    echo 'Volume has content. Initialization refused.' >&2
    exit 1
}
mkdir /var/lib/hdfs/.phase3-initialization
chown hadoop /var/lib/hdfs
temp=$(mktemp -d)
cp -R "$HADOOP_CONF_DIR"/. "$temp"/
chown -R hadoop "$temp"
chmod u+w "$temp" "$temp"/core-site.xml "$temp"/hdfs-site.xml
export HADOOP_CONF_DIR="$temp"
export ENSURE_NAMENODE_DIR=/var/lib/hdfs/name
su -p -s /bin/sh hadoop -c '/opt/starter.sh true'
test -f /var/lib/hdfs/name/current/VERSION
echo 'NameNode metadata VERSION exists.'

#!/usr/bin/python

import os

from containernet.net import Containernet
from containernet.cli import CLI
from containernet.term import makeTerm
from mininet.log import info, setLogLevel


def topology():
    "Create a network."
    DISPLAY_ID = 0
    net = Containernet(ipBase='10.200.0.0/24')

    os.system('sudo xhost +local:docker')
    os.system('export DISPLAY=:{}'.format(DISPLAY_ID))

    info("*** Creating nodes\n")
    s1 = net.addSwitch('s1', failMode="standalone")
    webserver = net.addDocker('webserver', dimage="ramonfontes/xss_attack", cpu_shares=20,
                              volumes=['/tmp/.X11-unix:/tmp/.X11-unix:rw'],
                              environment={'DISPLAY': ":{}".format(DISPLAY_ID)},
                              mac='00:00:00:00:00:01')
    chuck = net.addDocker('chuck', dimage="ramonfontes/seguranca", cpu_shares=20,
                          volumes=['/tmp/.X11-unix:/tmp/.X11-unix:rw'],
                          environment={'DISPLAY': ":{}".format(DISPLAY_ID)},
                          mac='00:00:00:00:00:02')

    info("*** Creating Links\n")
    net.addLink(s1, webserver)
    net.addLink(s1, chuck)

    info("*** Starting network\n")
    net.build()
    s1.start([])

    webserver.cmd("echo '10.200.0.1 webserver' >> /etc/hosts")
    chuck.cmd("echo '10.200.0.1 mysite.com' >> /etc/hosts")

    makeTerm(webserver, cmd="bash -c './main.sh; exec bash'")

    info("*** Running CLI\n")
    CLI(net)

    info("*** Stopping network\n")
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    topology()

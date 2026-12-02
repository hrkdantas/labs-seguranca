#!/usr/bin/python
import os
from mininet.log import setLogLevel, info
from containernet.cli import CLI
from containernet.net import Containernet


def topology():
    DISPLAY_ID = 0
    net = Containernet(ipBase='10.200.0.0/24')
    os.system('sudo xhost +local:docker')

    info('*** Criando os nos (alice e chuck)\n')
    s1 = net.addSwitch('s1', failMode="standalone")
    alice = net.addDocker('alice', dimage="ramonfontes/seguranca", cpu_shares=20,
                          volumes=['/tmp/.X11-unix:/tmp/.X11-unix:rw'],
                          environment={'DISPLAY': ":{}".format(DISPLAY_ID)},
                          mac='00:00:00:00:00:01')
    chuck = net.addDocker('chuck', dimage="ramonfontes/seguranca", cpu_shares=20,
                          volumes=['/tmp/.X11-unix:/tmp/.X11-unix:rw'],
                          environment={'DISPLAY': ":{}".format(DISPLAY_ID)},
                          mac='00:00:00:00:00:02')
    net.addLink(alice, s1)
    net.addLink(chuck, s1)

    info('*** Subindo a rede\n')
    net.build()
    net.addNAT().configDefault()
    s1.start([])
    chuck.cmd('echo 1 > /proc/sys/net/ipv4/ip_forward')

    info('*** Abrindo o CLI\n')
    CLI(net)
    net.stop()


if __name__ == '__main__':
    setLogLevel('info')
    topology()

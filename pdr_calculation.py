#!/usr/bin/env python3

from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink
import time
import subprocess
import threading

class SDNTreeTopo(Topo):
    def build(self, depth=2, fanout=4):
        # Create root switch
        root = self.addSwitch('s1', cls=OVSSwitch)
        
        # Level 1: fanout child switches
        child_switches = []
        for i in range(fanout):
            child = self.addSwitch(f's{i+2}', cls=OVSSwitch)
            self.addLink(root, child, cls=TCLink, bw=100)
            child_switches.append(child)
        
        # Level 2: hosts (each child switch has fanout hosts)
        host_id = 1
        for child in child_switches:
            for j in range(fanout):
                host = self.addHost(f'h{host_id}')
                self.addLink(child, host, cls=TCLink, bw=10)
                host_id += 1

def calculate_pdr():
    """Calculate Packet Delivery Ratio between hosts"""
    print("=== PDR Calculation Starting ===")
    
    # Get network object from global namespace
    global net
    if 'net' not in globals():
        print("Error: Network not initialized. Run topology_with_inject.py first!")
        return
    
    # Test PDR between h1 and h2 (you can modify these hosts as needed)
    sender = net.get('h1')
    receiver = net.get('h2')
    
    if not sender or not receiver:
        print("Error: Hosts h1 or h2 not found!")
        print("Available hosts:", [h.name for h in net.hosts])
        return
    
    print(f"Testing PDR from {sender.name} to {receiver.name}")
    
    # Start packet capture on receiver
    print("Starting packet capture on receiver...")
    receiver.cmd(f'tcpdump -i {receiver.defaultIntf().name} -w /tmp/received.pcap &')
    time.sleep(2)
    
    # Send packets from sender
    print("Sending test packets...")
    num_packets = 100
    sender.cmd(f'ping -c {num_packets} {receiver.IP()} > /tmp/sent_info.txt 2>&1 &')
    
    # Wait for transmission to complete
    time.sleep(15)
    
    # Stop packet capture
    receiver.cmd('pkill tcpdump')
    
    # Calculate PDR
    print("Calculating PDR...")
    try:
        # Count sent packets (from ping output)
        sent_result = sender.cmd('cat /tmp/sent_info.txt | grep "packets transmitted"')
        sent_packets = 0
        if "packets transmitted" in sent_result:
            sent_packets = int(sent_result.split()[0])
        
        # Count received packets (from pcap file)
        received_result = receiver.cmd('tcpdump -r /tmp/received.pcap 2>/dev/null | wc -l')
        received_packets = int(received_result.strip()) if received_result.strip().isdigit() else 0
        
        # Calculate PDR
        if sent_packets > 0:
            pdr = (received_packets / sent_packets) * 100
            print(f"Sent packets: {sent_packets}")
            print(f"Received packets: {received_packets}")
            print(f"PDR: {pdr:.2f}%")
        else:
            print("No packets were sent!")
            
    except Exception as e:
        print(f"Error calculating PDR: {e}")
    
    print("=== PDR Calculation Complete ===")

def run_pdr_test():
    """Function to be called from Mininet CLI"""
    calculate_pdr()

if __name__ == '__main__':
    setLogLevel('info')
    
    # Create topology
    topo = SDNTreeTopo(depth=2, fanout=4)
    
    # Create network with Ryu controller
    controller = RemoteController('c0', ip='127.0.0.1', port=6633)
    net = Mininet(topo=topo, switch=OVSSwitch, controller=controller, build=False)
    net.build()
    net.start()
    
    # Make net globally accessible for PDR calculation
    globals()['net'] = net
    
    print("=== Network Started ===")
    print("Available hosts:", [h.name for h in net.hosts])
    print("Available switches:", [s.name for s in net.switches])
    print("\nTo run PDR calculation from CLI, type: py run_pdr_test()")
    print("Or run: python3 -c \"exec(open('pdr_calculation.py').read()); run_pdr_test()\"")
    
    # Start CLI
    CLI(net)
    
    # Stop network
    net.stop()
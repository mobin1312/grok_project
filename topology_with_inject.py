from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink  # برای محدود کردن پهنای باند اگر نیاز به تست Flood باشد
import time

class SDNTreeTopo(Topo):
    def build(self, depth=2, fanout=4):
        # ایجاد سوئیچ root
        root = self.addSwitch('s1', cls=OVSSwitch)
        
        # سطح اول: fanout سوئیچ child
        child_switches = []
        for i in range(fanout):
            child = self.addSwitch(f's{i+2}', cls=OVSSwitch)
            self.addLink(root, child, cls=TCLink, bw=100)  # لینک با پهنای باند 100Mbps برای شبیه‌سازی واقعی
            child_switches.append(child)
        
        # سطح دوم: هاست‌ها (هر child سوئیچ fanout هاست دارد)
        host_id = 1
        for child in child_switches:
            for j in range(fanout):
                host = self.addHost(f'h{host_id}')
                self.addLink(child, host, cls=TCLink, bw=10)  # لینک هاست با پهنای باند کمتر
                host_id += 1

def calculate_pdr():
    """Calculate Packet Delivery Ratio between hosts"""
    print("=== PDR Calculation Starting ===")
    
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
    
    # ایجاد توپولوژی
    topo = SDNTreeTopo(depth=2, fanout=4)
    
    # ایجاد شبکه با کنترلر Ryu (روی localhost:6633)
    controller = RemoteController('c0', ip='127.0.0.1', port=6633)
    net = Mininet(topo=topo, switch=OVSSwitch, controller=controller, build=False)
    net.build()
    net.start()
    
    # مثال تزریق PCAP از دیتاست InSDN (فرض کنید h1 attacker است)
    # تغییر مسیر به فایل PCAP استخراج‌شده‌تان (مثل از OVS_Group.zip)
    pcap_path = '/home/mobin/thesis/grok/h4-TCP-flood.pcap'  # مثلاً 'OVS_attack.pcap'
    attacker_host = net.get('h1')
    info('*** Injecting PCAP traffic from InSDN dataset on h1...\n')
    attacker_host.cmd(f'tcpreplay --intf1={attacker_host.defaultIntf().name} {pcap_path} &')
    
    # Make functions available in CLI context
    globals()['run_pdr_test'] = run_pdr_test
    globals()['calculate_pdr'] = calculate_pdr
    
    # Print available commands
    print("\n=== Available Commands ===")
    print("Available hosts:", [h.name for h in net.hosts])
    print("Available switches:", [s.name for s in net.switches])
    print("\nTo run PDR calculation, type: py run_pdr_test()")
    print("To test connectivity, try: h1 ping h2")
    
    # باز کردن CLI برای کنترل دستی (مثل تست iperf یا hping3 برای حملات اضافی)
    CLI(net)
    
    #	stop شبکه
    net.stop()
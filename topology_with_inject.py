from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.cli import CLI
from mininet.log import setLogLevel, info
from mininet.link import TCLink  # برای محدود کردن پهنای باند اگر نیاز به تست Flood باشد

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
    
    # باز کردن CLI برای کنترل دستی (مثل تست iperf یا hping3 برای حملات اضافی)
    CLI(net)
    
    #	stop شبکه
    net.stop()
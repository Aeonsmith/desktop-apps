using System;
using System.Drawing;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Text;
using System.Windows.Forms;

namespace ArtemisGag
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            NetworkInterface[] adapters = NetworkInterface.GetAllNetworkInterfaces();
            bool isEthernet = false;
            StringBuilder details = new StringBuilder();

            foreach (NetworkInterface adapter in adapters)
            {
                if (adapter.OperationalStatus == OperationalStatus.Up && 
                    adapter.NetworkInterfaceType != NetworkInterfaceType.Loopback && 
                    adapter.NetworkInterfaceType != NetworkInterfaceType.Tunnel)
                {
                    bool isWired = adapter.NetworkInterfaceType == NetworkInterfaceType.Ethernet || 
                                   adapter.Description.IndexOf("Ethernet", StringComparison.OrdinalIgnoreCase) >= 0 || 
                                   adapter.Name.IndexOf("Ethernet", StringComparison.OrdinalIgnoreCase) >= 0;

                    string ipv4 = "No IPv4 assigned";
                    try
                    {
                        IPInterfaceProperties ipProps = adapter.GetIPProperties();
                        foreach (UnicastIPAddressInformation ip in ipProps.UnicastAddresses)
                        {
                            if (ip.Address.AddressFamily == AddressFamily.InterNetwork)
                            {
                                ipv4 = ip.Address.ToString();
                                break;
                            }
                        }
                    }
                    catch { }

                    string speed = (adapter.Speed / 1000000).ToString() + " Mbps";
                    if (adapter.Speed >= 1000000000)
                    {
                        speed = ((double)adapter.Speed / 1000000000.0).ToString("0.#") + " Gbps";
                    }

                    if (isWired)
                    {
                        isEthernet = true;
                        details.AppendLine(string.Format("• Interface: {0}\n  Type: Ethernet (Wired)\n  Speed: {1}\n  IPv4: {2}\n", adapter.Name, speed, ipv4));
                    }
                    else
                    {
                        details.AppendLine(string.Format("• Interface: {0}\n  Type: Wi-Fi / Wireless\n  Speed: {1}\n  IPv4: {2}\n", adapter.Name, speed, ipv4));
                    }
                }
            }

            string message;
            if (details.Length == 0)
            {
                message = "No active network adapters detected.";
            }
            else if (isEthernet)
            {
                message = "REMINDER: You are connected via ETHERNET (not Wi-Fi)!\n\n" + details.ToString().TrimEnd();
            }
            else
            {
                message = "WARNING: You are NOT on Ethernet!\n\n" + details.ToString().TrimEnd();
            }

            string title = "ArtemisGag - Connection Status";
            MessageBoxIcon icon = isEthernet ? MessageBoxIcon.Information : MessageBoxIcon.Warning;

            MessageBox.Show(message, title, MessageBoxButtons.OK, icon);
        }
    }
}

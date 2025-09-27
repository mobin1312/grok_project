from mininet.log import info


def run_ping_and_parse(src_host, destination_ip, count=10, interval_sec=0.2, timeout_sec=1):
	"""Run ping from src_host to destination_ip and parse sent/received to compute PDR.

	Returns: (sent, received, pdr_float_0_1, raw_output)
	"""
	ping_command = (
		f"ping -n -c {count} -i {interval_sec} -W {timeout_sec} {destination_ip}"
	)
	output = src_host.cmd(ping_command)

	sent_count = None
	received_count = None
	for line in output.splitlines():
		if "packets transmitted" in line and "received" in line:
			# Example: "10 packets transmitted, 10 received, 0% packet loss, time 9010ms"
			parts = [segment.strip() for segment in line.split(",")]
			try:
				sent_count = int(parts[0].split()[0])
				received_count = int(parts[1].split()[0])
			except Exception:
				# Fallback in case of unexpected format
				pass
			break

	if sent_count is None or received_count is None:
		raise RuntimeError(
			"Unable to parse ping output to determine sent/received packets.\n" + output
		)

	pdr_ratio = (received_count / float(sent_count)) if sent_count else 0.0
	return sent_count, received_count, pdr_ratio, output


def calculate_pdr(net, source_host_name="h1", destination_host_names=("h2", "h3"), count=10):
	"""Calculate and print PDR from source_host_name to each destination in destination_host_names.

	Use from Mininet CLI:
	- py from pdr_calculation import calculate_pdr; calculate_pdr(net)
	- or: py exec(open('pdr_calculation.py').read())
	"""
	try:
		source_host = net.get(source_host_name)
	except KeyError:
		info(f"*** Host {source_host_name} not found in net\n")
		return

	for destination_name in destination_host_names:
		try:
			destination_host = net.get(destination_name)
		except KeyError:
			info(f"*** Host {destination_name} not found in net\n")
			continue

		try:
			sent, received, pdr, _ = run_ping_and_parse(
				source_host, destination_host.IP(), count=count
			)
			info(
				f"PDR {source_host_name}->{destination_name}: "
				f"{received}/{sent} ({pdr * 100:.1f}%)\n"
			)
		except Exception as exc:
			info(
				f"*** Failed to compute PDR for {source_host_name}->{destination_name}: {exc}\n"
			)


if __name__ == "__main__":
	# When executed via Mininet CLI: "py exec(open('pdr_calculation.py').read())",
	# the CLI provides a global 'net'. Detect and run automatically.
	try:
		net  # type: ignore[name-defined]
		_has_net = True
	except NameError:
		_has_net = False

	if _has_net:
		calculate_pdr(net)  # type: ignore[name-defined]
	else:
		print(
			"This script should be run from Mininet CLI.\n"
			"Use: py exec(open('pdr_calculation.py').read())\n"
			"Or: py from pdr_calculation import calculate_pdr; calculate_pdr(net)"
		)


import nidaqmx
from nidaqmx.system import System

sys = System.local()
for dev in sys.devices:
	print(f"Name={dev.name}, Product={dev.product_type}, Serial={dev.serial_num}")
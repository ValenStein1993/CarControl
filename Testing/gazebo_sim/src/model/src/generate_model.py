import os
import yaml
from ament_index_python.packages import get_package_share_directory
from jinja2 import Environment, FileSystemLoader

script_path = os.path.dirname(os.path.abspath(__file__))

config_veh = os.path.join(script_path, 'config_veh.yaml')
with open(config_veh, 'r') as f:
    config_veh = yaml.safe_load(f)

config_interface = os.path.join(script_path, 'config_interface.yaml')
with open(config_interface, 'r') as f:
    config_interface = yaml.safe_load(f)

env = Environment(loader=FileSystemLoader(script_path))
print(f"script_path: {script_path}")
template = env.get_template("template_carmodel.sdf.jinja")
sdf = template.render(**config_veh, **config_interface)

with open(os.path.join(script_path, "carmodel.sdf"), "w") as f:
    f.write(sdf)
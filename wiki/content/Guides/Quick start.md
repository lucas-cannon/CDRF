---
title: Quick start
summary: "Install the package, check the example robot, and load it in MuJoCo."
order: 1
---
From nothing to a walking robot's model in MuJoCo. You need Python 3.10 or later, and git.

```mermaid
flowchart LR
    I["install"] --> C["<b>cdrf check</b><br/>is the file right?"]
    C --> V["<b>cdrf convert</b><br/>writes walker.xml"]
    V --> M["load it<br/>in MuJoCo"]
```

## 1. Install
In a virtual environment:

```bash
git clone -b lucas/small-core https://github.com/lucas-cannon/CDRF.git
cd CDRF
pip install . "mujoco<4.1"
```

`mujoco` is only for the last step.

## 2. Check the example
```bash
cdrf check examples/walker.cdrf
```

It prints nothing, which means that nothing is wrong. Had the robot joined its left foot to a port that isn't there, it
would say where:

```text
/robots/walker/edges/e2/graph/ends/knee/port:
  there is no port 'tip' on 'l1' (there is in, out)
```

## 3. Convert it
```bash
cdrf convert examples/walker.cdrf --to mjcf -o out/walker.xml
```

```text
out/walker.xml (out/walker.xml.json reports 8 default, 14 dropped)
```

The second file, the sidecar, lists what MuJoCo has no place for, such as the limits on joint speed. See
[[Converters/index|Converters]].

## 4. Load it
```python
import mujoco

model = mujoco.MjModel.from_xml_path("out/walker.xml")
data = mujoco.MjData(model)
data.ctrl[:] = 0.5                # all five motors, half on
for _ in range(100):
    mujoco.mj_step(model, data)
print(data.joint("e0/0").qpos)    # the left hip has turned
```

The file holds the robot and no floor, so the walker falls while its legs turn.

## Next
| To | Go to |
|---|---|
| see what is in the file | [[Complete example]] |
| make your own parts | [[Guides/Writing a space\|Writing a space]] |
| do the same from Python | [[Guides/Python API\|Python API]] |

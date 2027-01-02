# Code from other people

`pynvml.py` is NVIDIA's Python module that asks the driver about the GPU. It is an unchanged copy, so please don't edit it.

| | |
|---|---|
| Source | [nvidia-ml-py](https://pypi.org/project/nvidia-ml-py/) on PyPI |
| Version | 13.620.70 |
| Licence | BSD-3-Clause, the text is at the top of the file |

**Why a copy, and not the package `python3-pynvml`?** That package needs a driver that was installed with `apt`. If somebody installed the driver with NVIDIA's own `.run` file, `apt` can't see it and adds parts of a second driver. The two versions don't fit together, and programs can't read the GPU any more.

**When is an update needed?** Only if you want to use a function that this version doesn't have. Newer drivers still answer the old questions.

To update:

1. Download the `.whl` file of the new version from the [list of files on PyPI](https://pypi.org/project/nvidia-ml-py/#files).
2. Take the module out of it. Run this in the `app` folder, with the path of your download:

   ```bash
   unzip -p ~/Downloads/nvidia_ml_py-13.620.70-py3-none-any.whl pynvml.py > third_party/pynvml.py
   ```

3. Change the version in the table above.

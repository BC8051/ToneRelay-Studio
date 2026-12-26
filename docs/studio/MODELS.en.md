# Huewright Studio Model Library

[繁體中文](MODELS.zh-TW.md) · [简体中文](MODELS.zh-CN.md) · **English**

## Included models

3.0 includes 15 model variants. Search by task, license or version. To use experimental MODNet, download or import it in the Portrait alpha matting category. Open AI Removal & Repair → Background, select MODNet and select the background. It uses CPU inference. The general subject option is still available.

[MODNet · SHA-256](../../MODEL_REGISTRY.json)

## Quality profiles

Choose Lite, Balanced, Professional or Maximum Quality. Since 2.8 every profile except Lite (U²-Net-P) selects the subject and the background with BiRefNet Lite, with a compatible fallback when memory is limited. You can override defaults and view the most recent benchmark and execution provider.

Get the full ZIP for your platform from [GitHub Releases](https://github.com/BC8051/Huewright-Studio/releases/latest). Extract it, launch the app, and click **Model** at the left edge of the window. Each row of the Model Library shows its use and availability. Model details identify its source and license. Included and installed models run offline.

## Switch or add models

1. Select a model, such as Depth Anything V2 Small FP32.
2. Select **Download / Resume** if the selected version is missing. For a manual install, download every file for that version from the [registry](../../MODEL_REGISTRY.json), then choose **Import from Folder**. Keep the depth model's .onnx and .onnx_data files in the same folder.
3. Huewright checks size and SHA-256 before activation. Use **Activate**, **Rollback**, or **Use Default Model** to switch between compatible versions.
4. **Remove Local Copy** removes files downloaded or imported into the model store. The installer manages embedded files. Supported model contracts are defined in the app registry.

## Background repair and custom models

- **Stray hair removal and background inpainting**. The full release selects LaMa FP32 by default and runs it on the local CPU. The compatible compact weights remain available in Model Library.
- **Developing a custom model**. New formats or input/output contracts require an inference adapter, pinned files and digests, and a code and weight license review.

## Scene model (2.8)

EoMT Small (TU/e, MIT, 96 MB) finds people, sky, buildings, plants, mountains, water and ground for the AI masks; it runs on the CPU. The weights are the authors' published file, unconverted. Without it AI Person and AI Sky fall back to the earlier models and the other five selections are not available.

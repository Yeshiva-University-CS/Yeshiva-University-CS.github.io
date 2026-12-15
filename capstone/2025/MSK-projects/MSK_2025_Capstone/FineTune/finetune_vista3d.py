from monai.utils import set_determinism
from monai.transforms import (
    EnsureChannelFirstd,
    Compose,
    CropForegroundd,
    LoadImaged,
    Orientationd,
    RandCropByPosNegLabeld,
    ScaleIntensityRanged,
    Spacingd,
    Invertd,
)
from monai.apps import download_url
from monai.networks.nets import vista3d132
from monai.apps.vista3d.sampler import sample_prompt_pairs
from monai.apps.vista3d.transforms import Relabeld, VistaPostTransformd
from monai.metrics import DiceMetric, compute_dice
from monai.losses import DiceLoss
from monai.inferers import sliding_window_inference
from monai.data import DataLoader, Dataset, CacheDataset
from monai.config import print_config
import torch
import matplotlib.pyplot as plt
import os
import glob
import argparse
import itertools


def finetune_vista3d(data_dir, label_lists, roi_size=96, gpu=0, max_epochs=10):
    """
    This is the function that actually runs the finetuning
    Note that this function is intended to be run in its own directory
    Saves the best model at best_metric_model.pth
    :param data_dir: Directory which contains training directory
        Must have training images in data_dir/imagesTr, and labels in data_dir/labelsTr
    :param label_lists: A map of values in the label besides 0 to VISTA-3D labels
        You can find the complete list of labels here: https://github.com/Project-MONAI/VISTA/blob/main/vista3d/data/jsons/label_dict.json
        A nested list, where each list contains the old label and its VISTA-3D replacement
        Example: [[1, 0], [2, 26]]
    :param roi_size: Size of the third dimension in the patch, must be divisible by 16
        Note that if you have an image with a third dimension smaller than 96, keeping the default value will lead to an error
    :param gpu: Which gpu to run on
    :param max_epochs: Number of epochs to train for

    """
    # Note: 
    os.environ["CUDA_VISIBLE_DEVICES"] = str(gpu)
    # Note: Due to the issues with downloading, I'm assuming it's already been downloaded and extracted
    # We start with 96 as the third number by default, but it's often too big. Must be a multiple of 16
    general_size = (96, 96, roi_size)
    

    # This is the experiment I'm trying, based on Google
    torch.multiprocessing.set_sharing_strategy('file_system')

    print_config()
    download_model()
    train_files, val_files = load_and_split_images(data_dir)

    set_determinism(seed=0)

    # In this case, user need to map the index in the original dataset label into the global class mapping defined in label_dict.
    # "1" represents spleen in original label, while "3" represents spleen as defined by label_dict. If the target organ is not
    # found in label_dict, user can use any value smaller than 512 (recommend using < 255 since Relabeld transform use torch.unit8).
    # Relabeld transform will map "1" to "3" in the groundtruth label. if "2" is liver in this dataset ("1" in label_dict, the mapping is [[1,3],[2,1]]
    label_mappings = {"default": label_lists}
    # label_set represents the class indexes after Relabeld that will be included during training. For finetuning, 0 can be included but not necessary.
    label_set = set((label[1] for label in label_mappings['default']))
    label_set.add(0)
    label_set = sorted(list(label_set))

    device = torch.device("cuda:0")
    
    model, best_metric, best_metric_epoch, graphing_data = train_model(train_files, val_files, label_mappings, label_set, device, max_epochs=max_epochs, general_size=general_size)

    print(f"train completed, best_metric: {best_metric:.4f} " f"at epoch: {best_metric_epoch}")
    plot_train_val_curves(max_epochs, graphing_data)

    eval_metric = evaluate_model(model, val_files, label_mappings, label_set, general_size, device)
    print("Metric on original image spacing: ", eval_metric)


def download_model():
    resource = "https://developer.download.nvidia.com/assets/Clara/monai/tutorials/model_zoo/model_vista3d.pt"
    if not os.path.exists("base_model.pt"):
        download_url(url=resource, filepath="base_model.pt")
    if os.path.exists("base_model.pt"):
        print("model downloaded successfully!")
    else:
        raise RuntimeError("Failed to download base model")


def load_and_split_images(data_dir):
    train_images = sorted(glob.glob(os.path.join(data_dir, "imagesTr", "*.nii.gz")))
    train_labels = sorted(glob.glob(os.path.join(data_dir, "labelsTr", "*.nii.gz")))
    data_dicts = [{"image": image_name, "label": label_name} for image_name, label_name in zip(train_images, train_labels)]
    number_val = int(len(data_dicts) * 0.2)
    print(f"Validation set size: {number_val}")
    return data_dicts[:-number_val], data_dicts[-number_val:]


def train_model(train_files, val_files, label_mappings, label_set, device, max_epochs=10, general_size=(96, 96, 96), max_point=5, max_prompt=32, max_backprompt=4, max_foreprompt=None, drop_label_prob=0.2, drop_point_prob=0.2):
    """
    Trains VISTA-3D finetuning. Saves the best model at best_metric_model.pth
    :param train_files: dict of image and label for each train image
    :param val_files: like train_files, but for validation data
    :param label_mappings: dict of "default" to a nested list, where each list contains the old label and its VISTA-3D replacement
    :param label_set: the class indexes after Relabeld that will be included during training
    :param device: PyTorch device to train model on
    :param max_epochs: number of epochs to train for
    :param general_size: roi_size extracted
    :param max_point: maximum sampled points in each iteration
    :param max_prompt: maximum sampled class prompt in each iteration
    :param max_backprompt: maximum sampled background class in each iteration
    :param max_foreprompt: maximum sampled foreground class in each iteration. None means use all.
    :drop_label_prob: randomly remove class prompt
    :drop_point_prob: randomly remove points
    """

    train_transforms = Compose(
        [
            LoadImaged(keys=["image", "label"]),
            EnsureChannelFirstd(keys=["image", "label"]),
            ScaleIntensityRanged(
                keys=["image"],
                a_min=-1000,
                a_max=1000,
                b_min=0.0,
                b_max=1.0,
                clip=True,
            ),
            Orientationd(keys=["image", "label"], axcodes="RAS"),
            Spacingd(keys=["image", "label"], pixdim=(1.5, 1.5, 1.5), mode=("bilinear", "nearest")),
            RandCropByPosNegLabeld(
                keys=["image", "label"],
                label_key="label",
                spatial_size=general_size,
                pos=1,
                neg=1,
                num_samples=2,
                image_key="image",
                image_threshold=0,
            ),
            Relabeld(keys="label", label_mappings=label_mappings, dtype=torch.uint8),
            # user can also add other random transforms
            # RandAffined(
            #     keys=['image', 'label'],
            #     mode=('bilinear', 'nearest'),
            #     prob=1.0, spatial_size=(96, 96, 96),
            #     rotate_range=(0, 0, np.pi/15),
            #     scale_range=(0.1, 0.1, 0.1)),
        ]
    )
    val_transforms = Compose(
        [
            LoadImaged(keys=["image", "label"]),
            EnsureChannelFirstd(keys=["image", "label"]),
            ScaleIntensityRanged(
                keys=["image"],
                a_min=-1000,
                a_max=1000,
                b_min=0.0,
                b_max=1.0,
                clip=True,
            ),
            Orientationd(keys=["image", "label"], axcodes="RAS"),
            Spacingd(keys=["image", "label"], pixdim=(1.5, 1.5, 1.5), mode=("bilinear", "nearest")),
            Relabeld(keys="label", label_mappings=label_mappings, dtype=torch.uint8),
        ]
    )

    train_ds = CacheDataset(data=train_files, transform=train_transforms, cache_rate=1.0, num_workers=4)
    # train_ds = Dataset(data=train_files, transform=train_transforms)

    # use batch_size=1 to load images and use RandCropByPosNegLabeld. only support batch size 1
    # to generate 2 x 4 images for network training
    train_loader = DataLoader(train_ds, batch_size=1, shuffle=True, num_workers=4)

    val_ds = CacheDataset(data=val_files, transform=val_transforms, cache_rate=1.0, num_workers=4)
    # val_ds = Dataset(data=val_files, transform=val_transforms)
    val_loader = DataLoader(val_ds, batch_size=1, num_workers=4)

    # standard PyTorch program style: create UNet, DiceLoss and Adam optimizer
    model = vista3d132(encoder_embed_dim=48, in_channels=1).to(device)
    model.load_state_dict(torch.load("base_model.pt", weights_only=True))
    loss_function = DiceLoss(to_onehot_y=False, sigmoid=True)
    optimizer = torch.optim.Adam(model.parameters(), 1e-5)
    dice_metric = DiceMetric(include_background=False, reduction="mean")

    val_interval = 1
    best_metric = -1
    best_metric_epoch = -1
    epoch_loss_values = []
    val_loss_values = []
    metric_values = []
    val_metric_values = []
    train_metric_values = [] # To store training Dice scores

    for epoch in range(max_epochs):
        print("-" * 10)
        print(f"epoch {epoch + 1}/{max_epochs}")
        model.train()
        epoch_loss = 0
        step = 0
        for batch_data in train_loader:
            step += 1
            inputs_all, labels_all = (
                batch_data["image"].to(device),
                batch_data["label"].to(device),
            )
            loss_batch = 0.0
            for i in range(labels_all.shape[0]):
                # Current vista training only support batch size 1.
                inputs = inputs_all[[i]]
                labels = labels_all[[i]]
                label_prompt, point, point_label, prompt_class = sample_prompt_pairs(
                    labels,
                    label_set,
                    max_point=max_point,
                    max_prompt=max_prompt,
                    max_backprompt=max_backprompt,
                    max_foreprompt=max_foreprompt,
                    drop_label_prob=drop_label_prob,
                    drop_point_prob=drop_point_prob,
                )
                if prompt_class is None:
                    continue
                optimizer.zero_grad()
                outputs = model(
                    input_images=inputs, point_coords=point, point_labels=point_label, class_vector=label_prompt
                )
                loss, loss_n = torch.tensor(0.0, device=device), torch.tensor(0.0, device=device)
                for id in range(len(prompt_class)):
                    loss += loss_function(outputs[[id]].float(), labels == prompt_class[id])
                    loss_n += 1.0
                loss /= max(loss_n, 1.0)
                loss.backward()
                optimizer.step()
                loss_batch += loss.item()
            epoch_loss += loss_batch / labels_all.shape[0]
            # print(
            #     f"{step}/{len(train_ds) // train_loader.batch_size}, " f"train_loss: {loss_batch/labels_all.shape[0]:.4f}"
            # )
        epoch_loss /= step
        epoch_loss_values.append(epoch_loss)
        epoch_dice = 1 - epoch_loss
        train_metric_values.append(epoch_dice)
        print(f"epoch {epoch + 1} average train loss: {epoch_loss:.4f}")
        print(f"epoch {epoch + 1} average train dice: {epoch_dice:.4f}")
        if (epoch + 1) % val_interval == 0:
            model.eval()
            dice_metric = []
            roi_size = general_size
            sw_batch_size = 1
            with torch.no_grad():
                for val_data in val_loader:
                    val_outputs = sliding_window_inference(
                        val_data["image"].to(device),
                        roi_size,
                        sw_batch_size,
                        model,
                        transpose=True,
                        class_vector=torch.tensor(label_set[1:], device=device),
                    )
                    # VistaPostTransformd requires "0" to be excluded from label_prompt
                    val_outputs = VistaPostTransformd(keys="pred")(
                        {"pred": val_outputs[0], "label_prompt": torch.tensor(label_set[1:], device=device)}
                    )["pred"]
                    _dice_metric = []
                    # Must loop to calculate dice for incontinuous class indexes. 0 is excluded.
                    for i in label_set[1:]:
                        _dice_metric.append(
                            compute_dice(
                                y_pred=val_outputs.unsqueeze(0) == i,
                                y=val_data["label"].to(device) == i,
                                include_background=False,
                            )
                        )
                    dice_metric.append(_dice_metric)
                metric = torch.nanmean(torch.tensor(dice_metric))
                metric_values.append(metric)
                val_loss = 1 - metric
                val_loss_values.append(val_loss)
                # print(f"val dice {metric}")
                # print(f"val loss {val_loss}")
                if metric > best_metric:
                    best_metric = metric
                    best_metric_epoch = epoch + 1
                    torch.save(model.state_dict(), "best_metric_model.pth")
                    print("saved new best metric model")
                print(
                    f"current epoch: {epoch + 1} current mean dice: {metric:.4f}"
                    f"\nbest mean dice: {best_metric:.4f} "
                    f"at epoch: {best_metric_epoch}"
                )

    return model, best_metric, best_metric_epoch, (val_interval, metric_values, epoch_loss_values, val_loss_values, train_metric_values)


def plot_train_val_curves(max_epochs, graphing_values):
    val_interval, metric_values, epoch_loss_values, val_loss_values, train_metric_values = graphing_values

    # Plotting overlaid training and validation metrics
    epochs = [i + 1 for i in range(max_epochs)]
    val_epochs = [val_interval * (i + 1) for i in range(len(metric_values))]

    plt.figure("metrics", (12, 5))

    plt.subplot(1, 2, 1)
    plt.title("Loss")
    plt.plot(epochs, epoch_loss_values, label="train loss")
    plt.plot(val_epochs, val_loss_values, label="val loss")
    plt.xlabel("epoch")
    plt.ylabel("loss")
    plt.legend()

    plt.subplot(1, 2, 2)
    plt.title("Dice Score")
    plt.plot(epochs, train_metric_values, label="train dice")
    plt.plot(val_epochs, metric_values, label="val dice")
    plt.xlabel("epoch")
    plt.ylabel("Dice score")
    plt.legend()

    plt.tight_layout()
    plt.savefig('training_metrics.png')


def evaluate_model(model, val_files, label_mappings, label_set, general_size, device):
    val_org_transforms = Compose(
        [
            LoadImaged(keys=["image", "label"]),
            EnsureChannelFirstd(keys=["image", "label"]),
            Orientationd(keys=["image"], axcodes="RAS"),
            Spacingd(keys=["image"], pixdim=(1.5, 1.5, 1.5), mode="bilinear"),
            ScaleIntensityRanged(
                keys=["image"],
                a_min=-1000,
                a_max=1000,
                b_min=0.0,
                b_max=1.0,
                clip=True,
            ),
            CropForegroundd(keys=["image"], source_key="image"),
            Relabeld(keys="label", label_mappings=label_mappings, dtype=torch.uint8),
        ]
    )

    val_org_ds = Dataset(data=val_files, transform=val_org_transforms)
    # only supports batch_size = 1
    val_org_loader = DataLoader(val_org_ds, batch_size=1, num_workers=4)

    post_transforms = Invertd(
        keys="pred",
        transform=val_org_transforms,
        orig_keys="image",
        meta_keys="pred_meta_dict",
        orig_meta_keys="image_meta_dict",
        meta_key_postfix="meta_dict",
        nearest_interp=False,
        to_tensor=True,
        device="cpu",
    )

    model.load_state_dict(torch.load("best_metric_model.pth", weights_only=True))
    model.eval()
    roi_size = general_size
    sw_batch_size = 2
    dice_metric = []
    with torch.no_grad():
        for val_data in val_org_loader:
            val_inputs = val_data["image"].to(device)
            val_outputs = None
            val_outputs = sliding_window_inference(
                val_inputs,
                roi_size,
                sw_batch_size,
                model,
                transpose=True,
                class_vector=torch.tensor(label_set[1:], device=device),
            )
            val_outputs = VistaPostTransformd(keys="pred")(
                {"pred": val_outputs, "label_prompt": torch.tensor(label_set[1:], device=device)}
            )["pred"]
            # post transform require input of [C, H, W, D], batch dimension needs to be removed.
            val_outputs = post_transforms({"image": val_data["image"][0], "pred": val_outputs[0]})["pred"]
            # compute metric for current iteration
            _dice_metric = []
            # Must loop to calculate dice for incontinuous class indexes.
            for i in label_set[1:]:
                _dice_metric.append(
                    compute_dice(
                        y_pred=val_outputs.unsqueeze(0).to(device) == i,
                        y=val_data["label"].to(device) == i,
                        include_background=False,
                    )
                )
            dice_metric.append(_dice_metric)
            print(dice_metric[-1])
        metric_org = torch.nanmean(torch.tensor(dice_metric))
        return metric_org.item()
    

def main():
    """
    :param data_dir: Directory which contains training directory
        Must have training images in data_dir/imagesTr, and labels in data_dir/labelsTr
    :param label_lists: A map of values in the label besides 0 to VISTA-3D labels
        You can find the complete list of labels here: https://github.com/Project-MONAI/VISTA/blob/main/vista3d/data/jsons/label_dict.json
        Give multiple arguments, the old label and its VISTA-3D replacement
        Example: 1 0 2 26
    :param roi_size: Size of the third dimension in the patch, must be divisible by 16
        Note that if you have an image with a third dimension smaller than 96, keeping the default value will lead to an error
    :param gpu: Which gpu to run on
    :param max_epochs: Number of epochs to train for
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("-d", "--data_dir", help="Directory which contains training directory Must have training images in data_dir/imagesTr, and labels in data_dir/labelsTr", required=True)
    parser.add_argument("-l", "--label_list", help="Each old label and its VISTA-3D replacement, like 1 0 2 23", nargs="+", type=int)
    parser.add_argument("-r", "--roi_size", help="Size of the third dimension in the patch, must be divisible by 16", type=int, default=96)
    parser.add_argument('-g', "--gpu", help="Which gpu to run on", type=int, default=0)
    parser.add_argument("-m", "--max_epochs", help="Number of epochs to train for", type=int, default=10)

    args = parser.parse_args()

    if args.roi_size % 16 != 0:
        raise ValueError(f"roi_size must be divisible by 16, you gave {args.roi_size}")
    if args.max_epochs < 1:
        raise ValueError(f'Max epochs must be positive, you gave {args.max_epochs}')
    input_list = args.label_list
    if len(args.label_list) % 2 != 0:
        raise ValueError(f'label_list must contain each old label with its new one, for an even number of requirements')
    label_list = [[old_label, new_label] for old_label, new_label in itertools.pairwise(input_list)]
    
    finetune_vista3d(args.data_dir, label_list, args.roi_size, args.gpu, args.max_epochs)


if __name__ == '__main__':
    main()

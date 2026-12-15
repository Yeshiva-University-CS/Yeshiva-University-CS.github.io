import SimpleITK as sitk
import numpy as np
import centroid


"""
Converts logical (voxel) coordinates (i, j, k) to physical (world) coordinates (X, Y, Z).

Parameters:
- image: SimpleITK Image object
- voxel_coords: Tuple (i, j, k) in logical (voxel) space

Returns:
- world_coords: Tuple (X, Y, Z) in physical (world) space
"""
def voxel_to_world(image, voxel_coords):
   
    origin = np.array(image.GetOrigin())      
    spacing = np.array(image.GetSpacing())    
    direction = np.array(image.GetDirection()).reshape(3, 3) 

    world_coords = np.dot(direction, np.multiply(voxel_coords, spacing)) + origin
    return tuple(world_coords)


"""
Converts physical (world) coordinates (X, Y, Z) to logical (voxel) coordinates (i, j, k).

Parameters:
- image: SimpleITK Image object
- world_coords: Tuple (X, Y, Z) in physical (world) space

Returns:
- voxel_coords: Tuple (i, j, k) in logical (voxel) space
"""
def world_to_voxel(image, world_coords):
    
    origin = np.array(image.GetOrigin())     
    spacing = np.array(image.GetSpacing())    
    direction = np.array(image.GetDirection()).reshape(3, 3)  

    voxel_coords = np.dot(np.linalg.inv(direction), (world_coords - origin) / spacing)
    return tuple(voxel_coords)


def distance_world_to_voxel(image, world_distance):
    """
    Converts a physical distance to voxels
    :param image: SimpleITK image that the distance is based on
    :param world_distance: physical distance in millimeters
    :return: a tuple of ints of the distances in pixel form
    """
    spacing = image.GetSpacing()
    return tuple([round(world_distance / space) for space in spacing])


"""
Example usage of voxel_to_world and world_to_voxel functions.
"""
def main():
    # Example usage
    image_path = "/Users/moshegoldring/MSK_Capstone/BoundingBoxGenerator/data/lung_066_label.nii.gz"  
    image = sitk.ReadImage(image_path)

    # Example Voxel and World Points
    voxel_point = centroid.calculate_mask_center_voxel_space(image_path)
    world_point = centroid.calculate_mask_center_physical_space(image_path)

    converted_world = voxel_to_world(image, voxel_point)
    converted_voxel = world_to_voxel(image, world_point)

    # Should be inverse of each other
    print(f"Voxel to World: {voxel_point} -> {converted_world}")
    print(f"World to Voxel: {world_point} -> {converted_voxel}")

if __name__ == "__main__":
    main()



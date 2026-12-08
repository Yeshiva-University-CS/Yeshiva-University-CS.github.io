package edu.yu.capstone.v2metadata;

/**
 * Implementations of this class streamline the conversion between JSON and TranscodingTask objects
 */

public interface TaskJSONConversionUtility {
    // Converts a TranscodingTask object to a string
    String taskToJSON(TranscodingTask task);

    // Converts task JSON to a TranscodingObject
    TranscodingTask jsonTask(String taskJSON);
}
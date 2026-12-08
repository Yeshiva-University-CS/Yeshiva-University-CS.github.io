package edu.yu.capstone.v2metadata;

/**
 * Implementations of this class perform useful calculations pertaining to segments and partitions
 */

public interface UtilityCalculations {
    public int numberOfPartitions();

    public int segmentsPerPartition();

    public int partitionDuration();

    public int numberOfSegments();

    public int getPartitionBySegment(int segmentNumber);
}
package edu.yu.capstone.v2metadata;

import org.json.JSONObject;

public class Segment {
    private int segmentOffset;
    private int partitionNumber;

    public Segment(int segmentId, int partitionNumber) {
        this.segmentOffset = segmentId;
        this.partitionNumber = partitionNumber;
    }

    public static Segment createFromJson(JSONObject json) {
        int offset = json.getInt("segmentOffset");
        int num = json.getInt("partitionNumber");
        // Parse other properties as needed from JSON
        return new Segment(offset, num );
    }

    public int getSegmentOffset() {
        return this.segmentOffset;
    }

    public int getPartitionNumber() {
        return this.partitionNumber;
    }

    public void setSegmentOffset(int offset) {
        this.segmentOffset = offset;
    }

    public void setPartitionNumber(int num) {
        this.partitionNumber = num;
    }
}
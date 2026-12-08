package koop;
import software.amazon.awssdk.core.interceptor.Context;
import software.amazon.awssdk.core.interceptor.ExecutionAttributes;
import software.amazon.awssdk.core.interceptor.ExecutionInterceptor;
import software.amazon.awssdk.http.SdkHttpRequest;

public class UnsignedPayloadInterceptor implements ExecutionInterceptor {
    @Override
    public SdkHttpRequest modifyHttpRequest(Context.ModifyHttpRequest context, ExecutionAttributes executionAttributes) {
        if (!context.httpRequest().headers().containsKey("x-amz-content-sha256")) {
            return context.httpRequest().toBuilder()
                    .putHeader("x-amz-content-sha256", "UNSIGNED-PAYLOAD")
                    .build();
        }
        return context.httpRequest();
    }
}
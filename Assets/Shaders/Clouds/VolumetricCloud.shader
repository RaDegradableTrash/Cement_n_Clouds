Shader "Hidden/Voyage/VolumetricClouds"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        Cull Off ZWrite Off ZTest Always

        HLSLINCLUDE
        #pragma target 4.5
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
        #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"

        #include "CloudDensity.hlsl"

        float4 _CloudHeights;
        float4 _CloudOffset;
        float4 _CloudTexelSize;
        float _Erosion;
        float _MaxCloudDistance;
        float _Extinction;
        float4 _VoyageCloudSunDirection;
        float4 _VoyageCloudSunColor;
        float4 _VoyageCloudAmbientColor;
        float4 _VoyageCloudTwilight;
        float4 _VoyageAtmosphereColor;
        float4 _VoyageAtmosphereRange;
        float _VoyageCloudLight;
        float _NoiseScale;
        float _Coverage;
        float _Density;
        float _PrimarySteps;
        float _LightSteps;
        float _ReflectionSteps;
        float4 _CloudReflectionOrigin;

        Varyings CloudVert(Attributes input)
        {
            Varyings output;
            UNITY_SETUP_INSTANCE_ID(input);
            UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
            output.positionCS = GetFullScreenTriangleVertexPosition(input.vertexID);
            // This pass uses DrawProcedural, not Blitter; it must not inherit
            // a previous blit's _BlitScaleBias when reconstructing sky rays.
            output.texcoord = GetFullScreenTriangleTexCoord(input.vertexID);
            return output;
        }

        float LightTransmittance(float3 positionWS, float filterWidth)
        {
            float3 lightDirection = normalize(_VoyageCloudSunDirection.xyz + float3(.0001, .0001, .0001));
            float thickness = _CloudHeights.y - _CloudHeights.x;
            // Independent of view-ray length: turning the camera cannot change self-shadowing.
            float exitDistance = lightDirection.y >= 0.0
                ? (_CloudHeights.y - positionWS.y) / max(.05, lightDirection.y)
                : (_CloudHeights.x - positionWS.y) / min(-.05, lightDirection.y);
            float lightDistance = min(max(0.0, exitDistance), thickness * 3.0);
            int steps = clamp((int)_LightSteps, 1, 8);
            float stepLength = lightDistance / steps;
            float opticalDepth = 0.0;
            [loop] for (int i = 0; i < steps; i++)
                opticalDepth += VoyageCloudDensity(positionWS + lightDirection * ((i + .5) * stepLength),
                    float4(_CloudHeights.xy, _NoiseScale, _Coverage), _CloudOffset.xy, _Density, _Erosion,
                    max(filterWidth, stepLength * .5)) * stepLength;
            return exp(-opticalDepth * _Extinction);
        }
        float CloudFogFactor(float distanceToSample)
        {
            if (_VoyageAtmosphereRange.w < .5 || _VoyageAtmosphereRange.z <= .001)
                return 0.0;

            float fogRange = max(1.0, _VoyageAtmosphereRange.y - _VoyageAtmosphereRange.x);
            float distanceFog = saturate((distanceToSample - _VoyageAtmosphereRange.x) / fogRange);
            // A soft ramp avoids a visible boundary while retaining the
            // distance haze used by the terrain and its silhouettes.
            distanceFog = distanceFog * distanceFog * (3.0 - 2.0 * distanceFog);
            return distanceFog * saturate(_VoyageAtmosphereRange.z);
        }

        half4 EmptyCloud()
        {
            return 0;
        }

        half4 TraceCloud(float3 rayOrigin, float3 rayDirection, float sceneDistance, int steps, float rayFootprint)
        {
            float startDistance;
            float endDistance;
            if (abs(rayDirection.y) < .0001)
            {
                // A near-horizontal ray can remain inside a cloud layer for
                // many kilometres; only march it when the camera is in-band.
                if (rayOrigin.y < _CloudHeights.x || rayOrigin.y > _CloudHeights.y)
                    return EmptyCloud();
                startDistance = 0.0;
                endDistance = _MaxCloudDistance;
            }
            else
            {
                float nearIntersection = (_CloudHeights.x - rayOrigin.y) / rayDirection.y;
                float farIntersection = (_CloudHeights.y - rayOrigin.y) / rayDirection.y;
                startDistance = max(0.0, min(nearIntersection, farIntersection));
                endDistance = min(_MaxCloudDistance, max(nearIntersection, farIntersection));
            }
            if (endDistance <= startDistance) return EmptyCloud();

            // Visibility distance and traversal length are different budgets.
            // A horizon ray may reach a cloud bank 100 km away, but marching
            // all 100 km at 64 samples produces box-shaped slices. Resolve the
            // first 10 km of the intersected bank at consistent spatial detail.
            endDistance = min(endDistance, startDistance + 10000.0);
            // Opaque depth clips integration, never redistributes every sample
            // in front of it. This keeps the cloud stable beside moving ridges.
            float visibleEnd = min(endDistance, sceneDistance);
            if (visibleEnd <= startDistance) return EmptyCloud();


            // Use regular centered samples. Per-pixel random ray jitter showed
            // up as white stippling across the sky at the reduced cloud scale.
            float transmittance = 1.0;
            float3 accumulated = 0.0;
            float3 sunDirection = normalize(_VoyageCloudSunDirection.xyz + float3(.0001, .0001, .0001));
            float sunPhase = saturate(dot(rayDirection, sunDirection) * .5 + .5);
            float phase = pow(sunPhase, 5.0);

            [loop]
            for (int i = 0; i < steps; i++)
            {
                float u0 = (float)i / steps;
                float u1 = (float)(i + 1) / steps;
                float intervalStart = lerp(startDistance, endDistance, u0);
                float intervalEnd = lerp(startDistance, endDistance, u1);
                if (intervalStart >= visibleEnd) break;
                float sampleWidth = (intervalEnd - intervalStart) * .5;
                float stepLength = min(intervalEnd, visibleEnd) - intervalStart;
                float distanceAlongRay = intervalStart + stepLength * .5;
                float3 samplePosition = rayOrigin + rayDirection * distanceAlongRay;
                float filterWidth = max(sampleWidth, distanceAlongRay * rayFootprint);
                float density = VoyageCloudDensity(samplePosition, float4(_CloudHeights.xy, _NoiseScale, _Coverage),
                    _CloudOffset.xy, _Density, _Erosion, filterWidth);
                density *= 1.0 - smoothstep(_MaxCloudDistance * .8, _MaxCloudDistance, distanceAlongRay);
                if (density > .002)
                {
                    // A deliberately soft extinction keeps the sky and fog
                    // visible through the cloud banks.
                    float extinction = density * stepLength * _Extinction;
                    float alpha = 1.0 - exp(-extinction);
                    float light = LightTransmittance(samplePosition, filterWidth);
                    float height = saturate((samplePosition.y - _CloudHeights.x) / (_CloudHeights.y - _CloudHeights.x));
                    float3 ambient = _VoyageCloudAmbientColor.rgb * lerp(.48, 1.12, height);
                    ambient *= lerp(float3(1,1,1), float3(1.15,.65,.9), _VoyageCloudTwilight.w);
                    ambient += _VoyageCloudTwilight.rgb * _VoyageCloudTwilight.w * .13;
                    // Broad multiple scattering keeps shadowed cloud bottoms soft.
                    light = light * .8 + .2;
                    float3 lighting = ambient + _VoyageCloudSunColor.rgb *
                                      (light * (.48 + phase * .85) * _VoyageCloudLight);
                    lighting += _VoyageCloudTwilight.rgb * _VoyageCloudTwilight.w *
                        (.06 + light * .45) * (.4 + phase * .6);

                    // RenderSettings fog does not affect a fullscreen raymarch,
                    // so explicitly haze each world-space cloud sample using
                    // the same palette and distance range as FogSystem.
                    float fogFactor = CloudFogFactor(distanceAlongRay);
                    float3 fogLitCloud = _VoyageAtmosphereColor.rgb * (.78 + phase * .38);
                    // Keep distant clouds tinted by the atmosphere without
                    // washing their shape into the sky's fog color.
                    lighting = lerp(lighting, fogLitCloud, fogFactor * .30);
                    accumulated += lighting * alpha * transmittance;
                    transmittance *= 1.0 - alpha;
                    if (transmittance < .025) break;
                }
            }
            return half4(accumulated, 1.0 - transmittance);
        }

        half4 FragCloud(Varyings input) : SV_Target
        {
            UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
            float2 uv = input.texcoord;
            float rawDepth = SampleSceneDepth(uv);
            bool skyPixel;
#if UNITY_REVERSED_Z
            skyPixel = rawDepth <= 0.000001;
#else
            skyPixel = rawDepth >= 0.999999;
#endif
            float3 rayOrigin = GetCameraPositionWS();
            // Reconstruct the ray with the same inverse VP transform used for
            // opaque depth below. That keeps cloud samples and scene depth in
            // exactly the same world-space camera basis while the view turns.
#if UNITY_REVERSED_Z
            float farDepth = .0001;
            float nearDepth = 1.0;
#else
            float farDepth = .9999;
            float nearDepth = UNITY_NEAR_CLIP_VALUE;
            rawDepth = lerp(UNITY_NEAR_CLIP_VALUE, 1.0, rawDepth);
#endif
            float3 farPositionWS = ComputeWorldSpacePosition(uv, farDepth, UNITY_MATRIX_I_VP);
            float3 rayDirection = normalize(farPositionWS - rayOrigin);
            if (unity_OrthoParams.w > .5)
            {
                rayOrigin = ComputeWorldSpacePosition(uv, nearDepth, UNITY_MATRIX_I_VP);
                rayDirection = normalize(farPositionWS - rayOrigin);
            }

            // Far horizon rays otherwise accumulate density through tens of
            // kilometres and turn the whole sky opaque. Fog handles the
            // remaining distance beyond this cloud detail range.
            float maximumDistance = _MaxCloudDistance;
            float sceneDistance = maximumDistance;
            if (!skyPixel)
            {
                float3 scenePositionWS = ComputeWorldSpacePosition(uv, rawDepth, UNITY_MATRIX_I_VP);
                sceneDistance = min(maximumDistance, distance(scenePositionWS, rayOrigin));
            }

            // Evaluate derivatives outside the divergent march. The footprint
            // follows the actual low-resolution pixel and FOV, rather than a
            // hard-coded angle which aliases on wider views and smaller buffers.
            float rayFootprint = max(length(ddx(rayDirection)), length(ddy(rayDirection)));
            return TraceCloud(rayOrigin, rayDirection, sceneDistance, clamp((int)_PrimarySteps, 8, 96), rayFootprint);
        }

        half4 FragReflection(Varyings input) : SV_Target
        {
            float longitude = (input.texcoord.x - .5) * TWO_PI;
            float elevation = input.texcoord.y * HALF_PI;
            float3 direction = float3(sin(longitude) * cos(elevation), sin(elevation), cos(longitude) * cos(elevation));
            float rayFootprint = max(length(ddx(direction)), length(ddy(direction)));
            return TraceCloud(_CloudReflectionOrigin.xyz, direction, _MaxCloudDistance, clamp((int)_ReflectionSteps, 8, 64), rayFootprint);
        }
        TEXTURE2D_X(_VoyageCloudTexture);
        TEXTURE2D(_CloudHistoryTexture);
        float4x4 _CloudPreviousVP;
        float2 _CloudHistoryWindDelta;
        float _CloudHistoryWeight;

        half4 FragStabilize(Varyings input) : SV_Target
        {
            float2 uv = input.texcoord;
            half4 current = SAMPLE_TEXTURE2D_X(_VoyageCloudTexture, sampler_LinearClamp, uv);
            if (_CloudHistoryWeight <= 0 || current.a < .005) return current;
            float depth = SampleSceneDepth(uv);
#if UNITY_REVERSED_Z
            if (depth > .000001) return current;
            float farDepth = .0001;
#else
            if (depth < .999999) return current;
            float farDepth = .9999;
#endif
            float3 origin = GetCameraPositionWS();
            float3 direction = normalize(ComputeWorldSpacePosition(uv, farDepth, UNITY_MATRIX_I_VP) - origin);
            if (direction.y <= .0001 || origin.y >= _CloudHeights.x) return current;
            float entry = (_CloudHeights.x - origin.y) / direction.y;
            float weight = _CloudHistoryWeight * smoothstep(3000.0, 8000.0, entry);
            if (weight <= 0) return current;
            float3 world = origin + direction * ((_CloudHeights.x + (_CloudHeights.y-_CloudHeights.x)*.35 - origin.y) / direction.y);
            world.xz += _CloudHistoryWindDelta;
            float4 previousClip = mul(_CloudPreviousVP, float4(world, 1));
            if (previousClip.w <= 0) return current;
            float2 previousUV = previousClip.xy / previousClip.w * .5 + .5;
#if UNITY_UV_STARTS_AT_TOP
            previousUV.y = 1.0 - previousUV.y;
#endif
            if (any(previousUV <= 0) || any(previousUV >= 1)) return current;
            // Clamp to this frame's local range so moving silhouettes and
            // lighting changes cannot leave an old cloud trailing behind.
            half4 low = current, high = current;
            [unroll] for (int y=-1; y<=1; y++)
            [unroll] for (int x=-1; x<=1; x++)
            {
                half4 tap = SAMPLE_TEXTURE2D_X(_VoyageCloudTexture, sampler_LinearClamp, uv + float2(x,y)*_CloudTexelSize.xy);
                low = min(low, tap); high = max(high, tap);
            }
            half4 history = SAMPLE_TEXTURE2D(_CloudHistoryTexture, sampler_LinearClamp, previousUV);
            return lerp(current, clamp(history, low, high), weight);
        }

        float CloudEyeDepth(float rawDepth)
        {
            if (unity_OrthoParams.w < .5) return LinearEyeDepth(rawDepth, _ZBufferParams);
#if UNITY_REVERSED_Z
            rawDepth = 1.0 - rawDepth;
#endif
            return lerp(_ProjectionParams.y, _ProjectionParams.z, rawDepth);
        }

        half4 FragComposite(Varyings input) : SV_Target
        {
            UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
            half4 scene = SAMPLE_TEXTURE2D_X(_BlitTexture, sampler_LinearClamp, input.texcoord);
            // Bilateral upsample: never blend a sky texel across a nearer silhouette.
            float depth = SampleSceneDepth(input.texcoord);
            // Test the full-resolution camera-to-surface segment before any
            // low-resolution filtering/history can contaminate a foreground pixel.
#if UNITY_REVERSED_Z
            bool hasSurface = depth > .000001;
            float clipDepth = depth;
#else
            bool hasSurface = depth < .999999;
            float clipDepth = lerp(UNITY_NEAR_CLIP_VALUE, 1.0, depth);
#endif
            if (hasSurface)
            {
                float surfaceY = ComputeWorldSpacePosition(input.texcoord, clipDepth, UNITY_MATRIX_I_VP).y;
                float cameraY = GetCameraPositionWS().y;
                if (max(cameraY, surfaceY) < _CloudHeights.x || min(cameraY, surfaceY) > _CloudHeights.y)
                    return scene;
            }
            float eyeDepth = CloudEyeDepth(depth);
            float2 pixel = input.texcoord * _CloudTexelSize.zw - .5;
            float2 basePixel = floor(pixel);
            float2 fraction = frac(pixel);
            half4 cloud = 0;
            float totalWeight = 0;
            [unroll] for (int y = 0; y < 2; y++)
            {
                [unroll] for (int x = 0; x < 2; x++)
                {
                    float2 tapUv = (basePixel + float2(x, y) + .5) * _CloudTexelSize.xy;
                    float tapDepth = CloudEyeDepth(SampleSceneDepth(tapUv));
                    float weight = (x == 0 ? 1.0 - fraction.x : fraction.x)
                                 * (y == 0 ? 1.0 - fraction.y : fraction.y);
                    weight *= exp(-abs(tapDepth - eyeDepth) / max(1.0, eyeDepth * .01));
                    cloud += SAMPLE_TEXTURE2D_X(_VoyageCloudTexture, sampler_PointClamp, tapUv) * weight;
                    totalWeight += weight;
                }
            }
            // At thin foreground geometry no low-resolution sample may match.
            // Re-evaluate just these edge pixels at their actual scene depth.
            [branch] if (totalWeight > .001) cloud /= totalWeight;
            else cloud = FragCloud(input);
            // Empty or invalid cloud data must preserve the source image.
            if (cloud.a != cloud.a || cloud.a <= 0.0001h) return scene;
            // Radiance is premultiplied during integration. The cloud depth
            // clipping in the raymarch keeps clouds behind foreground objects.
            return half4(scene.rgb * (1.0h - cloud.a) + cloud.rgb, scene.a);
        }
        ENDHLSL

        Pass
        {
            Name "CloudRaymarch"
            HLSLPROGRAM
            #pragma vertex CloudVert
            #pragma fragment FragCloud
            ENDHLSL
        }

        Pass
        {
            Name "CloudComposite"
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment FragComposite
            ENDHLSL
        }
        Pass
        {
            Name "CloudReflectionPanorama"
            HLSLPROGRAM
            #pragma vertex CloudVert
            #pragma fragment FragReflection
            ENDHLSL
        }
        Pass
        {
            Name "CloudStabilization"
            HLSLPROGRAM
            #pragma vertex CloudVert
            #pragma fragment FragStabilize
            ENDHLSL
        }
    }
}

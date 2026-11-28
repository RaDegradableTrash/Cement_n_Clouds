Shader "Character/Player Hair Gradient"
{
    Properties {
        _TopColor("Top", Color) = (.24,.49,.66,1)
        _BottomColor("Bottom", Color) = (.025,.12,.23,1)
        _MinHeight("Minimum local height", Float) = 0
        _MaxHeight("Maximum local height", Float) = 1
        _GradientAxis("Height axis", Vector) = (0,1,0,0)
    }
    SubShader {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _TopColor, _BottomColor;
        float4 _GradientAxis;
        float _MinHeight, _MaxHeight;
        CBUFFER_END
        ENDHLSL
        Pass {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            struct A { float4 positionOS:POSITION; float3 normalOS:NORMAL; float2 restHeight:TEXCOORD3; };
            struct V { float4 positionCS:SV_POSITION; float3 normalWS:TEXCOORD0; float3 positionWS:TEXCOORD1; float height:TEXCOORD2; };
            V Vert(A a) {
                V o; VertexPositionInputs p=GetVertexPositionInputs(a.positionOS.xyz);
                o.positionCS=p.positionCS; o.positionWS=p.positionWS;
                o.normalWS=TransformObjectToWorldNormal(a.normalOS);
                o.height=a.restHeight.y>.5?a.restHeight.x:saturate((dot(a.positionOS.xyz,_GradientAxis.xyz)-_MinHeight)/max(.0001,_MaxHeight-_MinHeight)); return o;
            }
            half4 Frag(V i, FRONT_FACE_TYPE face:FRONT_FACE_SEMANTIC):SV_Target {
                half3 n=normalize(i.normalWS)*IS_FRONT_VFACE(face,1,-1);
                Light l=GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half3 lighting=SampleSH(n)+l.color*saturate(dot(n,l.direction))*l.shadowAttenuation*l.distanceAttenuation;
                // Match URP's light loops so the hair receives the same fill lights as the body.
                #if defined(_ADDITIONAL_LIGHTS) || defined(_ADDITIONAL_LIGHTS_VERTEX)
                InputData inputData=(InputData)0;
                inputData.positionWS=i.positionWS;
                inputData.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.positionCS);
                #if USE_CLUSTER_LIGHT_LOOP
                for(uint lightIndex=0;lightIndex<min(URP_FP_DIRECTIONAL_LIGHTS_COUNT,MAX_VISIBLE_LIGHTS);lightIndex++) {
                    Light extra=GetAdditionalLight(lightIndex,i.positionWS,half4(1,1,1,1));
                    lighting+=extra.color*saturate(dot(n,extra.direction))*extra.distanceAttenuation*extra.shadowAttenuation;
                }
                #endif
                uint lightCount=GetAdditionalLightsCount();
                LIGHT_LOOP_BEGIN(lightCount)
                    Light extra=GetAdditionalLight(lightIndex,i.positionWS,half4(1,1,1,1));
                    lighting+=extra.color*saturate(dot(n,extra.direction))*extra.distanceAttenuation*extra.shadowAttenuation;
                LIGHT_LOOP_END
                #endif
                return half4(lerp(_BottomColor.rgb,_TopColor.rgb,i.height)*lighting,1);
            }
            ENDHLSL
        }
        Pass {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            // The imported hair has an inner and outer shell. Casting back faces
            // lets the biased inner shell shadow the outer shell and creates bands.
            ZWrite On ZTest LEqual ColorMask 0 Cull Back
            HLSLPROGRAM
            #pragma vertex ShadowPassVertex
            #pragma fragment ShadowPassFragment
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/Shaders/ShadowCasterPass.hlsl"
            ENDHLSL
        }
        Pass {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R Cull Off
            HLSLPROGRAM
            #pragma vertex DepthOnlyVertex
            #pragma fragment DepthOnlyFragment
            #include "Packages/com.unity.render-pipelines.universal/Shaders/DepthOnlyPass.hlsl"
            ENDHLSL
        }
        Pass {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormalsOnly" }
            ZWrite On Cull Off
            HLSLPROGRAM
            #pragma vertex DepthNormalsVertex
            #pragma fragment DepthNormalsFragment
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            #include "Packages/com.unity.render-pipelines.universal/Shaders/DepthNormalsPass.hlsl"
            ENDHLSL
        }
    }
}

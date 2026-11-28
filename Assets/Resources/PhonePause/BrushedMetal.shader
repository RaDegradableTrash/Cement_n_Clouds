Shader "Voyage/Phone/Brushed Metal"
{
    Properties
    {
        _BaseColor ("Alloy tint", Color) = (.25,.31,.34,1)
        _Smoothness ("Polish", Range(0,1)) = .7
        _HoverLight ("Pointer", Vector) = (0,0,0,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="UniversalForwardOnly" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _BaseColor, _HoverLight;
            float _Smoothness;
            CBUFFER_END
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 normalVS : TEXCOORD0; float3 positionVS : TEXCOORD1; float2 uv : TEXCOORD2; float4 screen : TEXCOORD3; };
            Varyings vert(Attributes input)
            {
                Varyings o;
                VertexPositionInputs p = GetVertexPositionInputs(input.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionVS = p.positionVS;
                o.normalVS = TransformWorldToViewDir(TransformObjectToWorldNormal(input.normalOS));
                o.uv = input.uv;
                o.screen = ComputeScreenPos(o.positionCS);
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                // A camera-relative studio reflection keeps the pause terminal legible at night.
                float3 r = reflect(normalize(i.positionVS), normalize(i.normalVS));
                float stripe = dot(r.xy,float2(.87,-.49));
                float width = lerp(.14,.035,_Smoothness);
                float key = 1-smoothstep(.025,.025+width,abs(stripe+.14));
                float strip = 1-smoothstep(.04,.16,abs(r.y-.44));
                float room = lerp(.10,.65,smoothstep(-.58,.75,r.y));
                float brushPhase = i.uv.y*550;
                float grain = sin(brushPhase+sin(i.uv.x*14))*saturate(1-fwidth(brushPhase)*.32);
                float2 d = i.screen.xy/i.screen.w-_HoverLight.xy;
                d *= float2(_HoverLight.w,1);
                float glint = exp(-dot(d*d,float2(95,290)))*_HoverLight.z;
                float3 metal = lerp(float3(.42,.46,.49),sqrt(max(_BaseColor.rgb,0)),.58);
                return half4(metal*(room+.68*key+.44*strip+.25*glint)*(1+.035*grain),1);
            }
            ENDHLSL
        }
        // Clouds sample the opaque depth prepass, not just forward-pass depth.
        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode"="DepthNormalsOnly" }
            ZWrite On
            HLSLPROGRAM
            #pragma vertex normalsVert
            #pragma fragment normalsFrag
            #pragma multi_compile_fragment _ _GBUFFER_NORMALS_OCT
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Packing.hlsl"
            struct DepthAttributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; };
            struct DepthVaryings { float4 positionCS : SV_POSITION; float3 normalWS : TEXCOORD0; };
            DepthVaryings normalsVert(DepthAttributes input)
            {
                DepthVaryings output;
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                return output;
            }
            half4 normalsFrag(DepthVaryings input) : SV_Target
            {
                float3 normal = normalize(input.normalWS);
                #if defined(_GBUFFER_NORMALS_OCT)
                float2 oct = PackNormalOctQuadEncode(normal);
                return half4(PackFloat2To888(saturate(oct * .5 + .5)), 0);
                #else
                return half4(normal, 0);
                #endif
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On
            ColorMask R
            HLSLPROGRAM
            #pragma vertex depthVert
            #pragma fragment depthFrag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            float4 depthVert(float4 positionOS : POSITION) : SV_POSITION
            {
                return TransformObjectToHClip(positionOS.xyz);
            }
            half depthFrag(float4 positionCS : SV_POSITION) : SV_Target
            {
                return positionCS.z;
            }
            ENDHLSL
        }
    }
}

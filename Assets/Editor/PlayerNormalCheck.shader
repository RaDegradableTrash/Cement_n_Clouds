Shader "Hidden/Player Normal Check"
{
    Properties {
        _GradientOnly("Gradient only", Float)=0
        _GradientAxis("Axis",Vector)=(0,1,0,0)
        _MinHeight("Minimum",Float)=0
        _MaxHeight("Maximum",Float)=1
        _TopColor("Top",Color)=(1,1,1,1)
        _BottomColor("Bottom",Color)=(0,0,0,1)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct Attributes { float4 positionOS:POSITION; float3 normalOS:NORMAL; float2 restHeight:TEXCOORD3; };
            float _GradientOnly,_MinHeight,_MaxHeight;
            float4 _GradientAxis,_TopColor,_BottomColor;
            struct Varyings { float4 positionCS:SV_POSITION; float3 normalWS:TEXCOORD0; float height:TEXCOORD1; };
            Varyings Vert(Attributes input)
            {
                Varyings output;
                output.positionCS=TransformObjectToHClip(input.positionOS.xyz);
                output.normalWS=TransformObjectToWorldNormal(input.normalOS);
                output.height=input.restHeight.y>.5?input.restHeight.x:saturate((dot(input.positionOS.xyz,_GradientAxis.xyz)-_MinHeight)/max(.0001,_MaxHeight-_MinHeight));
                return output;
            }
            half4 Frag(Varyings input, FRONT_FACE_TYPE face:FRONT_FACE_SEMANTIC):SV_Target
            {
                if(_GradientOnly>.5)return half4(lerp(_BottomColor.rgb,_TopColor.rgb,input.height),1);
                half3 normal=normalize(input.normalWS)*IS_FRONT_VFACE(face,1,-1);
                return half4(normal*.5+.5,1);
            }
            ENDHLSL
        }
    }
}

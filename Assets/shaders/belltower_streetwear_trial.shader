// belltower_streetwear_trial: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Belltower scanned street stone: world-space dry patina trial";

#include "sbox/pass.slangh"

Mode( Forward );
Mode( Depth, S_MODE_DEPTH );
Mode( ToolsShadingComplexity, "tools_shading_complexity.shader" );
    #include "common/features.hlsl"

    #include "common/shared.hlsl"

struct VertexInput
{
    #include "common/vertexinput.hlsl"
};
struct PixelInput
{
    #include "common/pixelinput.hlsl"
};
#if ( PROGRAM == VFX_PROGRAM_VS )
    #include "common/vertex.hlsl"
    [shader( "vertex" )] PixelInput MainVs( VertexInput i ) { return FinalizeVertex( ProcessVertex( i ) ); }

#endif // VS

#if ( PROGRAM == VFX_PROGRAM_PS )
    #define CUSTOM_TEXTURE_FILTERING 1
    SamplerState TextureFiltering < Filter( ANISOTROPIC ); MaxAniso( 8 ); AddressU( WRAP ); AddressV( WRAP ); >;
    #include "common/utils/Material.CommonInputs.hlsl"
    #include "common/pixel.hlsl"
    CreateInputTexture2D( TextureHeight, Linear, 8, "", "_height", "Relief,20/10", Default( 1 ) );
    Texture2D g_tHeight < Channel( R, Box( TextureHeight ), Linear ); OutputFormat( ATI1N ); SrgbRead( false ); >;
    float2 g_vStoneUvScale < Default2( 1, 1 ); UiGroup( "Relief,20/20" ); >;
    float g_flReliefDepth < Default( .8 ); Range( 0, 4 ); UiGroup( "Relief,20/30" ); >;
    float g_flStoneRoughness < Default( 1 ); Range( .5, 2 ); UiGroup( "Relief,20/40" ); >;
    float g_flStoneRoughnessMin < Default( .55 ); Range( 0, 1 ); UiGroup( "Relief,20/45" ); >;
    float2 g_vReliefFade < Default2( 700, 1800 ); UiGroup( "Relief,20/50" ); >;

    // Two terrain-scale masks add subtle non-periodic variation across the
    // entire town, independently of the repeating photographed stone UVs.
    float g_flStreetWearStrength < Default( 0 ); Range( 0, .35 ); UiGroup( "Street wear,30/10" ); >;
    float2 g_vStreetWearScale < Default2( 230, 690 ); UiGroup( "Street wear,30/20" ); >;

    float StreetHash( float2 p )
    {
        float3 v = frac( float3( p.x, p.y, p.x ) * .1031 );
        v += dot( v, v.yzx + 33.33 );
        return frac( ( v.x + v.y ) * v.z );
    }

    float StreetNoise( float2 point )
    {
        float2 cell = floor( point );
        float2 blend = frac( point );
        blend = blend * blend * ( 3.0 - 2.0 * blend );
        float low = lerp( StreetHash( cell ), StreetHash( cell + float2( 1, 0 ) ), blend.x );
        float high = lerp( StreetHash( cell + float2( 0, 1 ) ), StreetHash( cell + float2( 1, 1 ) ), blend.x );
        return lerp( low, high, blend.y );
    }

    // White is the stone's crest at the mesh surface. Only the joints recess.
    // Preserve base derivatives for all samples, including after the ray march,
    // so discontinuities in the traced UV cannot select a blurry mip level.
    float2 TraceRelief( float2 uv, float2 dx, float2 dy, float2 ray, float facing )
    {
        int steps = (int)lerp( 28.0, 10.0, saturate( facing ) );
        float layer = 1.0 / steps;
        float2 delta = ray * layer;
        float2 at = uv;
        float depth = 0;
        float surface = 1.0 - g_tHeight.SampleGrad( TextureFiltering, at, dx, dy ).r;
        float previous = surface;
        [loop] for ( int n = 0; n < steps && depth < surface; ++n )
        {
            previous = surface - depth;
            at -= delta;
            depth += layer;
            surface = 1.0 - g_tHeight.SampleGrad( TextureFiltering, at, dx, dy ).r;
        }
        float after = surface - depth;
        float weight = saturate( after / min( after - previous, -.00001 ) );
        return lerp( at, at + delta, weight );
    }

    [shader( "pixel" )] float4 MainPs( PixelInput i ) : SV_Target0
    {
        Material m = Material::Init( i );
        #if !S_MODE_DEPTH
        float2 uv = i.vTextureCoords.xy * g_vStoneUvScale;
        float2 dx = ddx( uv ), dy = ddy( uv );
        float3 n = normalize( i.vNormalWs );
        float3 toCamera = g_vCameraPositionWs - m.WorldPosition;
        float distance = length( toCamera );
        float3 view = toCamera / max( distance, .001 );
        float facing = dot( view, n );
        float fade = 1.0 - smoothstep( g_vReliefFade.x, g_vReliefFade.y, distance );
        [branch] if ( fade > .001 && g_flReliefDepth > 0 && facing > .01 )
        {
            // UV gradients in world space make depth an inch measurement,
            // independent of mesh UV scale, mirrored faces or tangent handedness.
            float3 px = ddx( m.WorldPosition ), py = ddy( m.WorldPosition );
            float3 a = cross( py, n ), b = cross( n, px );
            float determinant = dot( px, a );
            if ( abs( determinant ) > 1e-10 )
            {
                float3 gu = ( dx.x * a + dy.x * b ) / determinant;
                float3 gv = ( dx.y * a + dy.y * b ) / determinant;
                float2 ray = float2( dot( view, gu ), dot( view, gv ) );
                ray *= g_flReliefDepth * fade / max( facing, .14 );
                uv = TraceRelief( uv, dx, dy, ray, facing );
            }
        }
        float4 color = g_tColor.SampleGrad( TextureFiltering, uv, dx, dy );
        float4 normal = g_tNormal.SampleGrad( TextureFiltering, uv, dx, dy );
        float4 rma = g_tRma.SampleGrad( TextureFiltering, uv, dx, dy );
        m.Albedo = color.rgb * g_flTintColor * i.vVertexColor.rgb;
        // Patina follows world position, not the 2-metre scan tile; no abrupt
        // boundaries appear at mesh edges or between the mirrored town halves.
        [branch] if ( g_flStreetWearStrength > .001 )
        {
            float2 world = m.WorldPosition.xy;
            float coarse = StreetNoise( ( world + float2( 127, -301 ) ) / max( g_vStreetWearScale.y, 1 ) );
            float fine = StreetNoise( ( world + float2( -421, 187 ) ) / max( g_vStreetWearScale.x, 1 ) );
            float patina = smoothstep( .25, .73, coarse * .62 + fine * .38 );
            m.Albedo *= 1.0 - g_flStreetWearStrength * patina;
        }

        m.Normal = TransformNormal( DecodeNormal( normal.xyz ), i.vNormalWs, i.vTangentUWs, i.vTangentVWs );
        m.Roughness = max( g_flStoneRoughnessMin, pow( max( rma.r, .05 ), g_flStoneRoughness ) );
        m.AmbientOcclusion = rma.b;
        m.TintMask = normal.a;
        m.TextureCoords = uv;
        #endif
        m.Metalness = 0;
        m.Transmission = 0;
        m.Opacity = 1;
        return ShadingModelStandard::Shade( i, m );
    }

#endif // PS


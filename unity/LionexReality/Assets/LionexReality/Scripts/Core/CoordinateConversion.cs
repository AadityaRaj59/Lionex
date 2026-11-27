using System;

namespace Lionex.Reality.Core
{
    /// <summary>Engine-free 3-vector (scene space or Unity space, depending on context).</summary>
    public readonly struct Vec3 : IEquatable<Vec3>
    {
        public readonly double X, Y, Z;
        public Vec3(double x, double y, double z) { X = x; Y = y; Z = z; }
        public static readonly Vec3 Zero = new Vec3(0, 0, 0);
        public static readonly Vec3 One = new Vec3(1, 1, 1);
        public double[] ToArray() => new[] { X, Y, Z };
        public bool Equals(Vec3 o) => X == o.X && Y == o.Y && Z == o.Z;
        public override bool Equals(object obj) => obj is Vec3 v && Equals(v);
        public override int GetHashCode() => (X, Y, Z).GetHashCode();
        public override string ToString() => $"({X:0.###}, {Y:0.###}, {Z:0.###})";
    }

    /// <summary>Engine-free unit quaternion (x, y, z, w).</summary>
    public readonly struct Quat
    {
        public readonly double X, Y, Z, W;
        public Quat(double x, double y, double z, double w) { X = x; Y = y; Z = z; W = w; }
    }

    /// <summary>
    /// The Lionex scene format follows the web viewer (three.js): right-handed,
    /// Y up, metres, Euler angles in degrees applied in 'XYZ' order.
    /// Unity is left-handed, Y up. Converting = mirroring the Z axis:
    ///   position (x, y, z)        → (x, y, -z)
    ///   rotation quaternion q     → (-qx, -qy, qz, qw)
    /// Scale is unchanged. The mapping is its own inverse.
    /// </summary>
    public static class CoordinateConversion
    {
        const double Deg2Rad = Math.PI / 180.0;
        const double Rad2Deg = 180.0 / Math.PI;

        public static Vec3 PositionToUnity(Vec3 p) => new Vec3(p.X, p.Y, -p.Z);
        public static Vec3 PositionFromUnity(Vec3 p) => new Vec3(p.X, p.Y, -p.Z);

        /// <summary>three.js Euler (degrees, order XYZ) → quaternion (three.js space).</summary>
        public static Quat EulerXyzToQuat(Vec3 eulerDeg)
        {
            double c1 = Math.Cos(eulerDeg.X * Deg2Rad / 2), s1 = Math.Sin(eulerDeg.X * Deg2Rad / 2);
            double c2 = Math.Cos(eulerDeg.Y * Deg2Rad / 2), s2 = Math.Sin(eulerDeg.Y * Deg2Rad / 2);
            double c3 = Math.Cos(eulerDeg.Z * Deg2Rad / 2), s3 = Math.Sin(eulerDeg.Z * Deg2Rad / 2);
            // Same formula as THREE.Quaternion.setFromEuler for order 'XYZ'.
            return new Quat(
                s1 * c2 * c3 + c1 * s2 * s3,
                c1 * s2 * c3 - s1 * c2 * s3,
                c1 * c2 * s3 + s1 * s2 * c3,
                c1 * c2 * c3 - s1 * s2 * s3);
        }

        /// <summary>Quaternion (three.js space) → three.js Euler degrees, order XYZ.</summary>
        public static Vec3 QuatToEulerXyz(Quat q)
        {
            // Rotation matrix elements (three.js Matrix4.makeRotationFromQuaternion).
            double x2 = q.X + q.X, y2 = q.Y + q.Y, z2 = q.Z + q.Z;
            double xx = q.X * x2, xy = q.X * y2, xz = q.X * z2;
            double yy = q.Y * y2, yz = q.Y * z2, zz = q.Z * z2;
            double wx = q.W * x2, wy = q.W * y2, wz = q.W * z2;
            double m11 = 1 - (yy + zz), m12 = xy - wz, m13 = xz + wy;
            double m22 = 1 - (xx + zz), m23 = yz - wx;
            double m32 = yz + wx, m33 = 1 - (xx + yy);
            // Euler.setFromRotationMatrix, order 'XYZ'.
            double ey = Math.Asin(Math.Max(-1, Math.Min(1, m13)));
            double ex, ez;
            if (Math.Abs(m13) < 0.9999999)
            {
                ex = Math.Atan2(-m23, m33);
                ez = Math.Atan2(-m12, m11);
            }
            else
            {
                ex = Math.Atan2(m32, m22);
                ez = 0;
            }
            return new Vec3(Clean(ex * Rad2Deg), Clean(ey * Rad2Deg), Clean(ez * Rad2Deg));
        }

        public static Quat RotationToUnity(Vec3 eulerDegScene)
        {
            var q = EulerXyzToQuat(eulerDegScene);
            return new Quat(-q.X, -q.Y, q.Z, q.W);
        }

        public static Vec3 RotationFromUnity(Quat unityRotation)
        {
            var q = new Quat(-unityRotation.X, -unityRotation.Y, unityRotation.Z, unityRotation.W);
            return QuatToEulerXyz(q);
        }

        /// <summary>Round to 0.001 and turn -0 into 0 so commits stay tidy and stable.</summary>
        public static double Clean(double v)
        {
            var r = Math.Round(v, 3);
            return r == 0 ? 0 : r;
        }

        public static Vec3 Clean(Vec3 v) => new Vec3(Clean(v.X), Clean(v.Y), Clean(v.Z));
    }
}
